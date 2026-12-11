import reflex as rx
from kcal_tracker.states import TargetDialogState, NutritionState, Login


def navbar() -> rx.Component:
    """Material Dark Navigation bar header."""
    return rx.box(
        rx.flex(
            # Left: Brand logo & Title
            rx.hstack(
                rx.box(
                    rx.icon("flame", color="white", size=22),
                    style={
                        "background": "linear-gradient(135deg, #FF6B6B 0%, #FF8E53 100%)",
                        "padding": "8px",
                        "border_radius": "12px",
                        "box_shadow": "0 2px 10px rgba(255, 107, 107, 0.35)",
                        "display": "flex",
                        "align_items": "center",
                        "justify_content": "center",
                    },
                ),
                rx.vstack(
                    rx.hstack(
                        rx.heading("Kcal", size="5", weight="bold"),
                        rx.badge("AI Tracker", color_scheme="orange", variant="soft", size="1", radius="full"),
                        spacing="2",
                        align="center",
                    ),
                    rx.text(
                        "Smart Macro & Meal Tracking",
                        size="1",
                        color_scheme="gray",
                    ),
                    spacing="0",
                ),
                align="center",
                spacing="3",
            ),
            # Right: Action Buttons & Mode Toggle
            rx.hstack(
                rx.button(
                    rx.icon("target", size=16),
                    rx.text("Set Goals", display=rx.breakpoints(initial="none", sm="inline")),
                    variant="surface",
                    color_scheme="gray",
                    size="2",
                    on_click=TargetDialogState.open_modal,
                    style={"cursor": "pointer", "border_radius": "10px"},
                ),
                rx.button(
                    rx.icon("rotate-ccw", size=16),
                    rx.text("Reset", display=rx.breakpoints(initial="none", sm="inline")),
                    variant="soft",
                    color_scheme="red",
                    size="2",
                    on_click=NutritionState.clear_all_meals,
                    style={"cursor": "pointer", "border_radius": "10px"},
                ),
                rx.menu.root(
                    rx.menu.trigger(
                        rx.button(
                            rx.icon("circle-user", size=16),
                            variant="surface",
                            color_scheme="gray",
                            size="2",
                            title="Account",
                            style={"cursor": "pointer", "border_radius": "10px"},
                        ),
                    ),
                    rx.menu.content(
                        rx.text(Login.display_name, size="2", weight="bold", color_scheme="gray", padding_x="2", padding_y="1"),
                        rx.menu.separator(),
                        rx.cond(
                            Login.is_admin,
                            rx.fragment(
                                rx.menu.sub(
                                    rx.menu.sub_trigger(
                                        rx.icon("users", size=14),
                                        "Switch log",
                                    ),
                                    rx.menu.sub_content(
                                        rx.menu.item(
                                            "My own log",
                                            on_click=Login.switch_profile(""),
                                        ),
                                        rx.foreach(
                                            Login.switchable_profiles,
                                            lambda p: rx.menu.item(
                                                rx.cond(p.name != "", p.name, p.email),
                                                on_click=Login.switch_profile(p.email),
                                            ),
                                        ),
                                    ),
                                ),
                                rx.menu.separator(),
                            ),
                        ),
                        rx.menu.item(
                            rx.icon("log-out", size=14),
                            "Log out",
                            on_click=Login.logout,
                        ),
                        rx.menu.item(
                            rx.icon("monitor-smartphone", size=14),
                            "Log out on all devices",
                            color="red",
                            on_click=Login.logout_everywhere,
                        ),
                        align="end",
                    ),
                ),
                spacing="2",
                align="center",
            ),
            justify="between",
            align="center",
            width="100%",
            max_width="1280px",
            margin="0 auto",
            padding_x="4",
            padding_y="3",
        ),
        style={
            "border_bottom": "1px solid var(--gray-4)",
            "background": "rgba(18, 18, 20, 0.8)",
            "backdrop_filter": "blur(12px)",
            "position": "sticky",
            "top": "0",
            "z_index": "50",
            "width": "100%",
            # Installed app on iPhone draws under the status bar
            "padding_top": "env(safe-area-inset-top)",
        },
    )

