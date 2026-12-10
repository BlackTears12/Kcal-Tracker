import reflex as rx


class UIState(rx.State):
    """Manages the active content menubar tab. The chat opens and closes in the browser, see assets/chat.js."""
    active_tab: str = "meals"  # Options: "meals", "workouts", "body", "recipes", "all"

    def set_active_tab(self, tab: str):
        self.active_tab = tab

    @rx.var
    def is_meals_active(self) -> bool:
        return self.active_tab in ["meals", "all"]

    @rx.var
    def is_workouts_active(self) -> bool:
        return self.active_tab in ["workouts", "all"]

    @rx.var
    def is_body_active(self) -> bool:
        return self.active_tab in ["body", "all"]

    @rx.var
    def is_recipes_active(self) -> bool:
        return self.active_tab in ["recipes", "all"]

    @rx.var
    def is_all_active(self) -> bool:
        return self.active_tab == "all"
