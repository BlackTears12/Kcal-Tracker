import reflex as rx
from kcal_tracker.states import (
    ChatMessage,
    ChatState,
    UIState,
)


def render_chat_message(msg: ChatMessage) -> rx.Component:
    """Renders a compact chat message bubble in dark styling."""
    return rx.flex(
        rx.cond(
            msg.is_ai,
            # AI Message (Left Aligned)
            rx.hstack(
                rx.box(
                    rx.icon("sparkles", size=13, color="white"),
                    style={
                        "width": "24px",
                        "height": "24px",
                        "min_width": "24px",
                        "border_radius": "50%",
                        "background": "linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)",
                        "display": "flex",
                        "align_items": "center",
                        "justify_content": "center",
                        "margin_top": "2px",
                    },
                ),
                rx.vstack(
                    rx.box(
                        rx.vstack(
                            rx.cond(
                                msg.action != "",
                                rx.badge(
                                    msg.action,
                                    color_scheme="purple",
                                    variant="surface",
                                    size="1",
                                    radius="full",
                                ),
                            ),
                            rx.markdown(
                                msg.content,
                                style={
                                    "font_size": "14px",
                                    "line_height": "1.5",
                                    "color": "var(--gray-12)",
                                    "& p": {"margin_bottom": "4px", "&:last-child": {"margin_bottom": "0px"}},
                                    "& ul": {"padding_left": "16px", "margin_bottom": "4px"},
                                    "& ol": {"padding_left": "16px", "margin_bottom": "4px"},
                                    "& li": {"margin_bottom": "2px"},
                                },
                            ),
                            spacing="1",
                        ),
                        style={
                            "background": "var(--gray-3)",
                            "border": "1px solid var(--gray-5)",
                            "padding": "8px 11px",
                            "border_radius": "14px 14px 14px 4px",
                            "box_shadow": "0 1px 4px rgba(0, 0, 0, 0.12)",
                        },
                    ),
                    rx.text(
                        msg.time_str,
                        size="1",
                        color="var(--gray-9)",
                        style={"font_size": "10px", "padding_left": "4px"},
                    ),
                    spacing="1",
                    align="start",
                    max_width="86%",
                ),
                spacing="2",
                align="start",
                justify="start",
                width="100%",
            ),
            # User Message (Right Aligned)
            rx.flex(
                rx.vstack(
                    rx.box(
                        rx.vstack(
                            rx.cond(
                                msg.image_filename != "",
                                rx.link(
                                    rx.image(
                                        src=rx.get_upload_url(msg.image_filename),
                                        style={
                                            "max_width": "200px",
                                            "max_height": "160px",
                                            "border_radius": "8px",
                                            "object_fit": "cover",
                                            "margin_bottom": "4px",
                                            "border": "1px solid rgba(255, 255, 255, 0.2)",
                                        },
                                    ),
                                    href=rx.get_upload_url(msg.image_filename),
                                    is_external=True,
                                    title="Open full size",
                                ),
                            ),
                            rx.cond(
                                msg.content != "",
                                rx.text(
                                    msg.content,
                                    size="2",
                                    color="white",
                                    weight="medium",
                                    style={"white_space": "pre-wrap", "word_break": "break-word", "font_size": "14px", "line_height": "1.45"},
                                ),
                            ),
                            spacing="1",
                            align="end",
                        ),
                        rx.hstack(
                            rx.text(
                                msg.time_str,
                                size="1",
                                color="rgba(255, 255, 255, 0.75)",
                                style={"font_size": "10px"},
                            ),
                            rx.icon("check-check", size=11, color="rgba(255, 255, 255, 0.85)"),
                            spacing="1",
                            justify="end",
                            align="center",
                            width="100%",
                            margin_top="1px",
                        ),
                        style={
                            "background": "linear-gradient(135deg, #FF6B6B 0%, #FF8E53 100%)",
                            "padding": "8px 11px",
                            "border_radius": "14px 14px 4px 14px",
                            "box_shadow": "0 2px 8px rgba(255, 107, 107, 0.22)",
                        },
                    ),
                    spacing="1",
                    align="end",
                    max_width="84%",
                ),
                justify="end",
                width="100%",
            ),
        ),
        width="100%",
    )


def render_thinking_indicator() -> rx.Component:
    """Renders a compact typing indicator bubble on the left."""
    return rx.hstack(
        rx.box(
            rx.icon("sparkles", size=13, color="white"),
            style={
                "width": "24px",
                "height": "24px",
                "min_width": "24px",
                "border_radius": "50%",
                "background": "linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)",
                "display": "flex",
                "align_items": "center",
                "justify_content": "center",
                "margin_top": "2px",
            },
        ),
        rx.box(
            rx.hstack(
                rx.hstack(
                    rx.box(
                        style={
                            "width": "5px",
                            "height": "5px",
                            "border_radius": "50%",
                            "background": "var(--purple-9)",
                            "animation": "pulse 1.2s infinite ease-in-out both",
                        }
                    ),
                    rx.box(
                        style={
                            "width": "5px",
                            "height": "5px",
                            "border_radius": "50%",
                            "background": "var(--purple-9)",
                            "animation": "pulse 1.2s infinite ease-in-out both 0.2s",
                        }
                    ),
                    rx.box(
                        style={
                            "width": "5px",
                            "height": "5px",
                            "border_radius": "50%",
                            "background": "var(--purple-9)",
                            "animation": "pulse 1.2s infinite ease-in-out both 0.4s",
                        }
                    ),
                    spacing="1",
                    align="center",
                ),
                rx.text("AI is typing...", size="1", color="var(--gray-10)", style={"font_size": "11px"}),
                spacing="2",
                align="center",
            ),
            style={
                "background": "var(--gray-3)",
                "border": "1px solid var(--gray-5)",
                "padding": "7px 11px",
                "border_radius": "14px 14px 14px 4px",
            },
        ),
        spacing="2",
        align="start",
        justify="start",
        width="100%",
    )


def clear_chat_button() -> rx.Component:
    """Trash icon that asks before wiping the conversation."""
    return rx.alert_dialog.root(
        rx.alert_dialog.trigger(
            rx.icon_button(
                rx.icon("trash-2", size=16),
                variant="ghost",
                color_scheme="gray",
                size="2",
                title="Clear chat",
                style={"cursor": "pointer", "border_radius": "50%"},
            ),
        ),
        rx.alert_dialog.content(
            rx.alert_dialog.title("Clear chat?"),
            rx.alert_dialog.description(
                "The conversation will be deleted and the AI forgets it. Your logged meals and workouts are kept.",
                size="2",
            ),
            rx.flex(
                rx.alert_dialog.cancel(rx.button("Cancel", variant="soft", color_scheme="gray")),
                rx.alert_dialog.action(rx.button("Clear", color_scheme="red", on_click=ChatState.clear_chat)),
                spacing="3",
                justify="end",
                margin_top="16px",
            ),
            max_width="340px",
            style={"z_index": "1100"},
        ),
    )


SUGGESTIONS = [
    ("flame", "What's left today?", "How many calories and macros do I have left today?"),
    ("chef-hat", "Dinner idea", "Suggest a dinner that fits my remaining calories and macros."),
    ("utensils", "What should I eat next?", "Based on what I ate today, what should I eat next?"),
]


def suggestion_chips() -> rx.Component:
    """Starter prompts shown on a fresh chat, one tap sends them."""
    return rx.flex(
        *[
            rx.button(
                rx.icon(icon, size=14),
                label,
                variant="surface",
                color_scheme="purple",
                radius="full",
                size="2",
                on_click=ChatState.send_quick_prompt(prompt),
                style={"cursor": "pointer"},
            )
            for icon, label, prompt in SUGGESTIONS
        ],
        wrap="wrap",
        gap="2",
        padding_left="32px",
        width="100%",
    )


def chat_app_bar() -> rx.Component:
    """Compact chat header bar with avatar, online status, clear button, and close button."""
    return rx.flex(
        rx.hstack(
            # Contact Profile (Avatar with online dot + Name + Status)
            rx.hstack(
                rx.box(
                    rx.box(
                        rx.icon("bot", size=15, color="white"),
                        style={
                            "width": "28px",
                            "height": "28px",
                            "border_radius": "50%",
                            "background": "linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)",
                            "display": "flex",
                            "align_items": "center",
                            "justify_content": "center",
                        },
                    ),
                    rx.box(
                        style={
                            "position": "absolute",
                            "bottom": "0",
                            "right": "0",
                            "width": "8px",
                            "height": "8px",
                            "border_radius": "50%",
                            "background": rx.cond(ChatState.is_thinking, "var(--purple-9)", "#10B981"),
                            "border": "1.5px solid var(--gray-2)",
                        }
                    ),
                    position="relative",
                    display="inline-flex",
                ),
                rx.vstack(
                    rx.text("Kcal AI", size="2", weight="bold", color="var(--gray-12)"),
                    rx.cond(
                        ChatState.is_thinking,
                        rx.text("typing...", size="1", color="var(--purple-9)", weight="medium", style={"font_size": "10px"}),
                        rx.text("online", size="1", color="var(--gray-10)", style={"font_size": "10px"}),
                    ),
                    spacing="0",
                    align="start",
                ),
                spacing="2",
                align="center",
            ),
            spacing="2",
            align="center",
        ),
        # Right action icons: Clear chat + Close
        rx.hstack(
            clear_chat_button(),
            rx.icon_button(
                rx.icon("x", size=18),
                variant="ghost",
                color_scheme="gray",
                size="2",
                on_click=UIState.close_chat,
                title="Close",
                style={"cursor": "pointer", "border_radius": "50%"},
            ),
            spacing="1",
            align="center",
        ),
        justify="between",
        align="center",
        width="100%",
        padding="8px 12px",
        background="var(--gray-3)",
        border_bottom="1px solid var(--gray-4)",
        flex_shrink="0",
    )


def chat_messages_stream() -> rx.Component:
    """Compact scrollable chat messages feed."""
    return rx.auto_scroll(
        rx.vstack(
            rx.foreach(ChatState.history, render_chat_message),
            rx.cond(
                ChatState.show_suggestions,
                suggestion_chips(),
            ),
            rx.cond(
                ChatState.is_thinking,
                render_thinking_indicator(),
            ),
            spacing="3",
            width="100%",
        ),
        flex="1",
        min_height="0",
        overflow_y="auto",
        padding="10px 12px",
        background="var(--gray-1)",
        width="100%",
    )


def chat_composer() -> rx.Component:
    """Compact chat input composer pinned at bottom with picture upload support."""
    return rx.box(
        # Attached image staging banner
        rx.cond(
            ChatState.has_attached_image,
            rx.hstack(
                rx.image(
                    src=rx.get_upload_url(ChatState.uploaded_image_filename),
                    style={
                        "width": "34px",
                        "height": "34px",
                        "min_width": "34px",
                        "border_radius": "6px",
                        "object_fit": "cover",
                        "border": "1px solid var(--gray-6)",
                    },
                ),
                rx.vstack(
                    rx.text(
                        "Picture attached",
                        size="1",
                        weight="bold",
                        color="var(--gray-12)",
                        style={"font_size": "11px"},
                    ),
                    rx.text(
                        "Ready to send, add a note if you like",
                        size="1",
                        color="var(--gray-9)",
                        style={"font_size": "10px"},
                    ),
                    spacing="0",
                    align="start",
                ),
                rx.spacer(),
                rx.icon_button(
                    rx.icon("x", size=13),
                    size="1",
                    variant="ghost",
                    color_scheme="gray",
                    on_click=ChatState.clear_uploaded_image,
                    title="Remove picture",
                    style={"cursor": "pointer", "border_radius": "50%"},
                ),
                align="center",
                width="100%",
                padding="4px 8px",
                background="var(--gray-3)",
                border="1px solid var(--gray-5)",
                border_radius="10px",
                margin_bottom="6px",
            ),
        ),
        # Uploading progress banner
        rx.cond(
            ChatState.is_uploading,
            rx.hstack(
                rx.spinner(size="1", color="var(--purple-9)"),
                rx.text("Uploading picture...", size="1", color="var(--gray-10)", style={"font_size": "11px"}),
                align="center",
                spacing="2",
                padding="2px 4px",
                margin_bottom="4px",
            ),
        ),
        rx.form(
            rx.hstack(
                # Camera / Picture upload button (desktop click/drop + mobile camera/gallery)
                rx.upload(
                    rx.box(
                        rx.cond(
                            ChatState.is_uploading,
                            rx.spinner(size="1", color="var(--gray-11)"),
                            rx.icon(
                                "camera",
                                size=18,
                                color=rx.cond(ChatState.has_attached_image, "var(--purple-9)", "var(--gray-11)"),
                            ),
                        ),
                        title="Upload picture (camera or gallery)",
                        style={
                            "width": "40px",
                            "height": "40px",
                            "min_width": "40px",
                            "border_radius": "50%",
                            "background": rx.cond(ChatState.has_attached_image, "var(--purple-3)", "var(--gray-3)"),
                            "border": rx.cond(ChatState.has_attached_image, "1px solid var(--purple-7)", "1px solid var(--gray-5)"),
                            "display": "flex",
                            "align_items": "center",
                            "justify_content": "center",
                            "cursor": "pointer",
                            "transition": "all 0.15s ease",
                            "&:hover": {
                                "background": "var(--gray-4)",
                            },
                            "&:active": {
                                "transform": "scale(0.92)",
                            },
                        },
                    ),
                    id="chat_image_upload",
                    accept={"image/*": [".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".heif"]},
                    max_files=1,
                    border="none",
                    padding="0",
                    background="transparent",
                    on_drop=ChatState.handle_upload,
                ),
                # Stays editable while the AI answers so the mobile keyboard doesn't close,
                # handle_submit ignores sends until the answer is in
                rx.text_area(
                    placeholder=rx.cond(
                        ChatState.has_attached_image,
                        "Add a note or tap send",
                        "Message or snap a food pic",
                    ),
                    value=ChatState.chat_input,
                    on_change=ChatState.set_chat_input,
                    enter_key_submit=True,
                    enter_key_hint="send",
                    auto_height=True,
                    rows="1",
                    radius="large",
                    size="2",
                    width="100%",
                    style={
                        "min_height": "40px",
                        "max_height": "140px",
                        "font_size": "16px",
                        "line_height": "1.35",
                        "resize": "none",
                        "& textarea": {"padding": "9px 12px", "font_size": "16px"},
                    },
                ),
                rx.button(
                    rx.cond(
                        ChatState.is_thinking,
                        rx.spinner(size="1", color="white"),
                        rx.icon("arrow-up", size=15, color="white"),
                    ),
                    type="submit",
                    disabled=~ChatState.can_send,
                    title="Send",
                    style={
                        "width": "40px",
                        "height": "40px",
                        "min_width": "40px",
                        "border_radius": "50%",
                        "background": rx.cond(
                            ChatState.can_send,
                            "linear-gradient(135deg, #FF6B6B 0%, #FF8E53 100%)",
                            "var(--gray-5)",
                        ),
                        "display": "flex",
                        "align_items": "center",
                        "justify_content": "center",
                        "cursor": "pointer",
                        "border": "none",
                        "box_shadow": rx.cond(ChatState.can_send, "0 2px 6px rgba(255, 107, 107, 0.3)", "none"),
                        "transition": "all 0.15s ease",
                        "&:active": {
                            "transform": "scale(0.92)",
                        },
                    },
                ),
                spacing="2",
                align="end",
                width="100%",
            ),
            on_submit=ChatState.handle_submit,
            width="100%",
        ),
        padding="8px 10px",
        padding_bottom="max(8px, env(safe-area-inset-bottom))",
        background="var(--gray-2)",
        border_top="1px solid var(--gray-4)",
        width="100%",
        flex_shrink="0",
    )


def chat_body() -> rx.Component:
    """Chat container content for chat interface."""
    return rx.flex(
        chat_messages_stream(),
        chat_composer(),
        direction="column",
        flex="1",
        width="100%",
        overflow="hidden",
    )


def chat_dialog() -> rx.Component:
    """Compact docked chat window anchored cleanly in the bottom-right corner."""
    return rx.cond(
        UIState.is_chat_open,
        rx.box(
            chat_app_bar(),
            chat_messages_stream(),
            chat_composer(),
            style={
                "position": "fixed",
                "bottom": rx.breakpoints(initial="0", sm="20px"),
                "right": rx.breakpoints(initial="0", sm="20px"),
                "z_index": "1000",
                "width": rx.breakpoints(initial="100vw", sm="380px", md="400px"),
                "height": rx.breakpoints(initial="100dvh", sm="560px"),
                "max_height": rx.breakpoints(initial="100dvh", sm="calc(100dvh - 40px)"),
                "background": "var(--gray-2)",
                "border": rx.breakpoints(initial="none", sm="1px solid var(--gray-5)"),
                "border_radius": rx.breakpoints(initial="0", sm="18px"),
                "box_shadow": "0 12px 36px rgba(0, 0, 0, 0.5), 0 2px 8px rgba(0, 0, 0, 0.25)",
                "display": "flex",
                "flex_direction": "column",
                "overflow": "hidden",
            },
        ),
    )


def chat_fab() -> rx.Component:
    """Floating Action Button in the lower-right corner to open AI Agent Chat."""
    return rx.cond(
        ~UIState.is_chat_open,
        rx.box(
            rx.button(
                rx.hstack(
                    rx.icon("bot", size=22, color="white"),
                    rx.cond(
                        ChatState.is_thinking,
                        rx.spinner(size="1", color="white"),
                    ),
                    align="center",
                    spacing="1",
                ),
                on_click=UIState.open_chat,
                style={
                    "width": "50px",
                    "height": "50px",
                    "border_radius": "50%",
                    "background": "linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)",
                    "box_shadow": "0 4px 18px rgba(139, 92, 246, 0.45)",
                    "cursor": "pointer",
                    "display": "flex",
                    "align_items": "center",
                    "justify_content": "center",
                    "transition": "all 0.2s ease",
                    "border": "none",
                    "&:hover": {
                        "transform": "scale(1.06)",
                        "box_shadow": "0 6px 24px rgba(139, 92, 246, 0.6)",
                    },
                    "&:active": {
                        "transform": "scale(0.95)",
                    },
                },
            ),
            style={
                "position": "fixed",
                "bottom": rx.breakpoints(initial="16px", sm="20px"),
                "right": rx.breakpoints(initial="16px", sm="20px"),
                "z_index": "999",
            },
        ),
    )


def chat_section() -> rx.Component:
    """Embedded chat section card (compatibility helper)."""
    return rx.card(
        rx.flex(
            chat_app_bar(),
            chat_messages_stream(),
            chat_composer(),
            direction="column",
            height="460px",
            overflow="hidden",
            width="100%",
        ),
        size="1",
        style={
            "background": "var(--gray-2)",
            "border": "1px solid var(--gray-4)",
            "border_radius": "18px",
            "box_shadow": "0 8px 30px rgba(0, 0, 0, 0.25)",
            "padding": "0px",
            "overflow": "hidden",
        },
        width="100%",
    )
