import reflex as rx
from dataclasses import dataclass, field
from datetime import datetime
import pathlib
import kcal_tracker.models.agent as agent
import asyncio

from kcal_tracker.states.login_state import acting_user_id, current_user_id
from kcal_tracker.states.nutrition_state import NutritionState
from kcal_tracker.states.recipes_state import RecipesState
from kcal_tracker.states.body_state import BodyState

@dataclass
class ChatMessage:
    content: str = ""
    time: datetime = field(default_factory=datetime.now)
    time_str: str = ""
    is_ai: bool = False
    action: str = ""
    image_filename: str = ""

    def __post_init__(self):
        if not self.time_str and self.time:
            self.time_str = self.time.strftime("%I:%M %p").lstrip("0")

    def formatted_time(self) -> str:
        return self.time_str or self.time.strftime("%I:%M %p").lstrip("0")


def get_default_messages() -> list[ChatMessage]:
    return [
        ChatMessage(
            content="Hey there! 👋 I'm your Kcal AI Coach. Tell me what you ate (e.g. *'Log 2 eggs and toast for breakfast'*) or how you trained (e.g. *'I ran 5k in 30 minutes'*), upload a food photo, ask for recipe ideas, or check your remaining macros!",
            time=datetime.now(),
            time_str=datetime.now().strftime("%I:%M %p").lstrip("0"),
            is_ai=True,
            action="",
        )
    ]


# DOM id and form field name of the chat message box
CHAT_INPUT_ID = "kcal-chat-input"


class ChatState(rx.State):
    history: list[ChatMessage] = get_default_messages()
    uploaded_image: str = ""
    uploaded_image_filename: str = ""
    is_uploading: bool = False
    is_thinking: bool = False

    # Computed vars
    @rx.var
    def message_count(self) -> int:
        return len(self.history)

    @rx.var
    def has_messages(self) -> bool:
        return len(self.history) > 0

    @rx.var
    def has_attached_image(self) -> bool:
        return bool(self.uploaded_image_filename)

    @rx.var
    def can_send(self) -> bool:
        return not self.is_thinking and not self.is_uploading

    @rx.var
    def show_suggestions(self) -> bool:
        """Starter prompts while only the welcome message is shown."""
        return len(self.history) <= 1 and not self.is_thinking

    # Event handlers
    def set_thinking(self, val: bool):
        self.is_thinking = val

    def add_user_message(self, content: str, image_filename: str = ""):
        if not content.strip() and not image_filename:
            return
        now = datetime.now()
        user_msg = ChatMessage(
            content=content.strip(),
            time=now,
            time_str=now.strftime("%I:%M %p").lstrip("0"),
            is_ai=False,
            image_filename=image_filename,
        )
        self.history = self.history + [user_msg]

    def add_ai_message(self, content: str, action: str = ""):
        now = datetime.now()
        ai_msg = ChatMessage(
            content=content,
            time=now,
            time_str=now.strftime("%I:%M %p").lstrip("0"),
            is_ai=True,
            action=action,
        )
        self.history = self.history + [ai_msg]

    @rx.event
    async def handle_upload(self, files: list[rx.UploadFile]):
        if isinstance(files, rx.UploadFile):
            file_list = [files]
        elif isinstance(files, list):
            file_list = files
        else:
            file_list = []

        if not file_list or await current_user_id(self) is None:
            return

        self.is_uploading = True
        yield

        try:
            file = file_list[0]
            upload_data = await file.read()
            clean_filename = pathlib.Path(str(file.filename)).name.replace(" ", "_")
            unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{clean_filename}"
            outfile = rx.get_upload_dir() / unique_filename

            # Save the file to the app's upload directory
            with outfile.open("wb") as f:
                f.write(upload_data)

            # Store the filename to preview it in the UI and absolute path for the agent
            self.uploaded_image = str(outfile.absolute())
            self.uploaded_image_filename = unique_filename
        finally:
            self.is_uploading = False

    @rx.event
    def clear_uploaded_image(self):
        self.uploaded_image = ""
        self.uploaded_image_filename = ""

    # Background task so the session isn't locked while waiting for the AI
    @rx.event(background=True)
    async def handle_submit(self, form_data: dict):
        # The input is uncontrolled, the text only reaches the backend on send. Binding it to
        # state made every keystroke round-trip to the server and flicker on mobile
        user_text = str(form_data.get(CHAT_INPUT_ID, "")).strip()
        # The input stays editable while the AI answers. Enter then must not send a second
        # request, and the text the form cleared on submit is put back
        async with self:
            busy = self.is_thinking or self.is_uploading
        if busy:
            if user_text:
                yield rx.set_value(CHAT_INPUT_ID, user_text)
            return
        async with self:
            user_id = await acting_user_id(self)
            if self.is_thinking or self.is_uploading:
                return
            if user_id is None or (not user_text and not self.uploaded_image):
                return
            chat_key = await self._chat_key()
            img_path = self.uploaded_image
            img_filename = self.uploaded_image_filename

            self.uploaded_image = ""
            self.uploaded_image_filename = ""

            display_text = user_text if user_text else "Attached a picture"
            self.add_user_message(display_text, image_filename=img_filename)
            self.is_thinking = True
            day = (await self.get_state(NutritionState)).date_context

        prompt_to_send = user_text if user_text else "Please analyze this food / meal picture, describe what you see, estimate its calories and macros, or log it."
        declined = False
        try:
            # Leaves room for the client's retries and model fallback on overload
            response = await asyncio.wait_for(agent.send_prompt(user_id, day, prompt_to_send, img_path, chat_key=chat_key), timeout=120.0)
        except agent.AgentUnavailableError as e:
            response = f"⚠️ {e}"
            declined = True
        except asyncio.TimeoutError:
            response = "⚠️ The AI did not answer within 2 minutes, it may be overloaded. Please try again later."
            declined = True
        except Exception as e:
            print(f"Agent error: {e!r}")
            response = "⚠️ Something went wrong while talking to the AI. Please try again."

        async with self:
            if response:
                self.add_ai_message(response)
            # Give the request back so the user can resend it with one click
            restore_text = declined and not self.uploaded_image
            if restore_text:
                self.uploaded_image = img_path
                self.uploaded_image_filename = img_filename
            self.is_thinking = False
            # The agent may have changed meals, targets or recipes. Reload whichever log is
            # shown now, an admin may have switched logs while waiting
            shown_user_id = await acting_user_id(self)
            if shown_user_id is not None:
                nutrition_state = await self.get_state(NutritionState)
                nutrition_state._reload(shown_user_id)
                body_state = await self.get_state(BodyState)
                body_state._reload(shown_user_id)
            recipes_state = await self.get_state(RecipesState)
            recipes_state._reload()
        if restore_text and user_text:
            yield rx.set_value(CHAT_INPUT_ID, user_text)

    def send_quick_prompt(self, prompt_text: str):
        return ChatState.handle_submit({CHAT_INPUT_ID: prompt_text})

    async def clear_chat(self):
        chat_key = await self._chat_key()
        if chat_key is not None:
            agent.reset_chat(chat_key)
        self.history = get_default_messages()
        self.uploaded_image = ""
        self.uploaded_image_filename = ""
        self.is_thinking = False
        self.is_uploading = False

    async def _chat_key(self) -> str | None:
        """The AI conversation to use: an admin working on another user's log gets a separate one."""
        user_id = await current_user_id(self)
        acting_id = await acting_user_id(self)
        if user_id is None or acting_id is None:
            return None
        return user_id if acting_id == user_id else f"{user_id}->{acting_id}"
