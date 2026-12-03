import logging
import os
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field
from PIL import Image
from kcal_tracker.data.meal import *
from kcal_tracker.data.recipe import Recipe, Ingredient
from kcal_tracker.data.workout import Exercise, Workout, WorkoutType
from kcal_tracker.models.services import BodyService, DuplicateRecipeError, NutritionService, RecipeService
from kcal_tracker.data.body import STANDARD_SITES


@dataclass
class AgentContext:
    user_id: str
    day: date
    # Names of tools that changed the user's data while answering this prompt
    changes: list[str] = field(default_factory=list)


logger = logging.getLogger(__name__)


# The user and viewed day of the prompt being answered, read by the tools below
_context: ContextVar[AgentContext] = ContextVar("agent_context")


def _nutrition() -> NutritionService:
    return NutritionService(_context.get().user_id)


def _record_change(tool_name: str):
    _context.get().changes.append(tool_name)


class MealSchema(BaseModel):
    id: int = Field(default=0, description="The ID of the already logged meal, not used when logging a new meal")
    name: str = Field(description="Name of the meal")
    category: str = Field(default="Breakfast", description="Meal category: Breakfast, Lunch, Dinner, or Snack")
    calories: float = Field(description="Amount kcal of calories contained in the meal")
    protein_g: float = Field(description="grams of protein contained in the meal")
    carbs_g: float = Field(description="grams of carbs contained in the meal")
    fat_g: float = Field(description="grams of fat contained in the meal")
    amount: float = Field(default=1.0, description="Quantity / amount of the meal")
    unit: str = Field(default="g", description="Unit of measurement: g, dkg, kg, ml, dl, l, or serving")

    @classmethod
    def from_app_meal(cls, meal: Meal):
        return cls(
            id=meal.id,
            name=meal.name,
            category=meal.category.value,
            calories=meal.macros.calories,
            protein_g=meal.macros.protein,
            carbs_g=meal.macros.carbs,
            fat_g=meal.macros.fat,
            amount=meal.amount,
            unit=meal.unit.unit if isinstance(meal.unit, Unit) else str(meal.unit),
        )

    def to_app_meal(self) -> Meal:
        category = MealCategory.Breakfast
        try:
            category = MealCategory(self.category.strip().capitalize())
        except ValueError:
            pass
        return Meal(
            id=self.id,
            name=self.name,
            category=category,
            macros=MacroProfile(
                self.calories, self.protein_g, self.carbs_g, self.fat_g
            ),
            amount=self.amount,
            unit=Unit(self.unit),
        )


async def get_meals(category: str = "all") -> list[MealSchema]:
    """Returns the meals logged on the day the user is viewing.

    Args:
        category: optional meal category to filter by (breakfast, lunch, dinner, snack, or all)
    """
    meals = _nutrition().meals_on(_context.get().day)
    if category.strip().lower() != "all":
        meals = [m for m in meals if m.category.value.lower() == category.strip().lower()]
    return [MealSchema.from_app_meal(m) for m in meals]


async def add_meals(meals: list[MealSchema]) -> str:
    """Log a list of meals eaten by the user on the day they are viewing"""
    _record_change("add_meals")
    added = _nutrition().add_meals([m.to_app_meal() for m in meals], _context.get().day)
    return "Logged meals: " + ", ".join(f"{m.name} (id {m.id})" for m in added)


async def update_meal(meal: MealSchema) -> str:
    """Update a logged meal with the same id"""
    _record_change("update_meal")
    updated = _nutrition().update_meal(meal.to_app_meal())
    return f"Updated meal '{updated.name}'." if updated else f"Error: no logged meal with id {meal.id}."


async def remove_meal(id: int) -> str:
    """Remove the meal from the log with the specified id"""
    _record_change("remove_meal")
    return "Meal removed." if _nutrition().remove_meal(id) else f"Error: no logged meal with id {id}."


class ExerciseSchema(BaseModel):
    name: str = Field(description="Name of the exercise, e.g. Bench press, Squat, Pull-up")
    sets: int = Field(default=3, description="Number of sets")
    reps: int = Field(default=10, description="Repetitions per set")
    weight_kg: float = Field(default=0.0, description="Weight lifted in kg, 0 for bodyweight exercises")


class WorkoutSchema(BaseModel):
    id: int = Field(default=0, description="The ID of the already logged workout, not used when logging a new workout")
    name: str = Field(description="Name of the workout, e.g. 5k run, Upper body strength")
    type: str = Field(default="Other", description="Workout type: Cardio, Strength, Sports, Mobility, or Other")
    duration_min: float = Field(default=0.0, description="Duration of the workout in minutes")
    calories_burned: float = Field(description="Estimated kcal burned by the workout")
    distance_km: float = Field(default=0.0, description="Cardio only: distance covered in km")
    exercises: list[ExerciseSchema] = Field(default_factory=list, description="Strength only: the exercises done, one entry per exercise (or per weight if it changed between sets)")

    @classmethod
    def from_app_workout(cls, workout: Workout) -> "WorkoutSchema":
        return cls(
            id=workout.id,
            name=workout.name,
            type=workout.type.value,
            duration_min=workout.duration_min,
            calories_burned=workout.calories_burned,
            distance_km=workout.distance_km,
            exercises=[ExerciseSchema(name=e.name, sets=e.sets, reps=e.reps, weight_kg=e.weight_kg)
                       for e in workout.exercises],
        )

    def to_app_workout(self) -> Workout:
        workout_type = WorkoutType.Other
        try:
            workout_type = WorkoutType(self.type.strip().capitalize())
        except ValueError:
            pass
        return Workout(
            id=self.id,
            name=self.name,
            type=workout_type,
            duration_min=self.duration_min,
            calories_burned=self.calories_burned,
            distance_km=self.distance_km,
            exercises=[Exercise(name=e.name, sets=e.sets, reps=e.reps, weight_kg=e.weight_kg) for e in self.exercises],
        )


async def get_workouts() -> list[WorkoutSchema]:
    """Returns the workouts logged on the day the user is viewing."""
    return [WorkoutSchema.from_app_workout(w) for w in _nutrition().workouts_on(_context.get().day)]


async def add_workouts(workouts: list[WorkoutSchema]) -> str:
    """Log a list of workouts done by the user on the day they are viewing. Burned calories are added to the day's calorie budget."""
    _record_change("add_workouts")
    added = _nutrition().add_workouts([w.to_app_workout() for w in workouts], _context.get().day)
    return "Logged workouts: " + ", ".join(f"{w.name} (id {w.id})" for w in added)


async def update_workout(workout: WorkoutSchema) -> str:
    """Update a logged workout with the same id. Send the full workout including all its exercises, they replace the old list."""
    _record_change("update_workout")
    updated = _nutrition().update_workout(workout.to_app_workout())
    return f"Updated workout '{updated.name}'." if updated else f"Error: no logged workout with id {workout.id}."


async def remove_workout(id: int) -> str:
    """Remove the workout from the log with the specified id"""
    _record_change("remove_workout")
    return "Workout removed." if _nutrition().remove_workout(id) else f"Error: no logged workout with id {id}."


class BodyMeasurementSchema(BaseModel):
    site: str = Field(description="Body site, one of: " + ", ".join(STANDARD_SITES) + ". Other names are allowed for anything else")
    value_cm: float = Field(description="Circumference in cm")
    date: str = Field(default="", description="ISO date of the measurement, only set in results, not used when logging")


async def get_body_measurements() -> list[BodyMeasurementSchema]:
    """Returns all of the user's body measurements (circumferences in cm), oldest first."""
    return [BodyMeasurementSchema(site=m.site, value_cm=m.value_cm, date=m.date_iso)
            for m in BodyService(_context.get().user_id).all_measurements()]


async def log_body_measurements(measurements: list[BodyMeasurementSchema]) -> str:
    """Log body measurements (circumferences in cm) on the day the user is viewing, replacing that day's values for the same sites."""
    _record_change("log_body_measurements")
    BodyService(_context.get().user_id).set_day(_context.get().day, {m.site: m.value_cm for m in measurements})
    return "Logged: " + ", ".join(f"{m.site} {m.value_cm:g} cm" for m in measurements)


async def remove_body_measurement(site: str) -> str:
    """Remove the measurement of a body site logged on the day the user is viewing."""
    _record_change("remove_body_measurement")
    removed = BodyService(_context.get().user_id).remove(site, _context.get().day)
    return "Measurement removed." if removed else f"Error: no {site} measurement logged on this day."


class IngredientSchema(BaseModel):
    name: str = Field(description="Name of the ingredient (e.g. Oats, Chicken Breast, Almond Milk)")
    amount: float = Field(default=1.0, description="Quantity / amount of the ingredient")
    unit: str = Field(default="g", description="Unit of measurement: g, dkg, kg, ml, dl, l, or serving")
    calories_per_unit: float = Field(default=0.0, description="Calories in kcal per 1 unit of the ingredient")
    protein_per_unit: float = Field(default=0.0, description="Protein in grams per 1 unit of the ingredient")
    carbs_per_unit: float = Field(default=0.0, description="Carbs in grams per 1 unit of the ingredient")
    fat_per_unit: float = Field(default=0.0, description="Fat in grams per 1 unit of the ingredient")

    @classmethod
    def from_app_ingredient(cls, ingredient: Ingredient) -> "IngredientSchema":
        return cls(
            name=ingredient.name,
            amount=ingredient.amount,
            unit=ingredient.unit.unit if isinstance(ingredient.unit, Unit) else str(ingredient.unit),
            calories_per_unit=ingredient.macros_per_unit.calories,
            protein_per_unit=ingredient.macros_per_unit.protein,
            carbs_per_unit=ingredient.macros_per_unit.carbs,
            fat_per_unit=ingredient.macros_per_unit.fat,
        )

    def to_app_ingredient(self) -> Ingredient:
        return Ingredient(
            name=self.name,
            macros_per_unit=MacroProfile(
                calories=self.calories_per_unit,
                protein=self.protein_per_unit,
                carbs=self.carbs_per_unit,
                fat=self.fat_per_unit,
            ),
            amount=self.amount,
            unit=Unit(self.unit),
        )


class RecipeSchema(BaseModel):
    name: str = Field(description="Name of the recipe (unique identifier)")
    instructions: str = Field(default="", description="Detailed preparation and cooking instructions for the recipe")
    servings: int = Field(default=1, description="Amount of servings produced by the recipe")
    ingredients: list[IngredientSchema] = Field(default_factory=list, description="List of ingredients with quantities, units, and macros per 1 unit")

    @classmethod
    def from_app_recipe(cls, recipe: Recipe) -> "RecipeSchema":
        return cls(
            name=recipe.name,
            instructions=recipe.instructions,
            servings=recipe.servings,
            ingredients=[IngredientSchema.from_app_ingredient(ing) for ing in recipe.ingredients],
        )

    def to_app_recipe(self) -> Recipe:
        app_ingredients = [ing.to_app_ingredient() for ing in self.ingredients]
        return Recipe(
            name=self.name,
            instructions=self.instructions,
            servings=max(1, self.servings),
            ingredients=app_ingredients,
        )


async def get_recipes() -> list[RecipeSchema]:
    """Returns the list of saved recipes including their ingredients, servings, and instructions."""
    return [RecipeSchema.from_app_recipe(r) for r in RecipeService().list_recipes()]


async def add_recipe(recipe: RecipeSchema) -> str:
    """Create and save a new recipe with its ingredients, servings, and instructions. Recipe names must be unique."""
    _record_change("add_recipe")
    try:
        RecipeService().add_recipe(recipe.to_app_recipe())
    except DuplicateRecipeError as e:
        return f"Error: {e}"
    return f"Successfully saved recipe '{recipe.name}'."


async def update_recipe(recipe: RecipeSchema, adjust_logged_meals: bool = True) -> str:
    """Update an existing saved recipe with the specified name.

    Args:
        recipe: the full new version of the recipe
        adjust_logged_meals: also update the name and macros of meals already logged from this recipe
    """
    _record_change("update_recipe")
    service = RecipeService()
    existing = service.get_recipe(recipe.name)
    if existing is None:
        return f"Error: no saved recipe named '{recipe.name}'."
    app_recipe = recipe.to_app_recipe()
    app_recipe.id = existing.id
    service.update_recipe(app_recipe, adjust_logged_meals=adjust_logged_meals)
    return f"Updated recipe '{recipe.name}'."


async def remove_recipe(name: str) -> str:
    """Remove a recipe from the saved recipes collection with the specified name."""
    _record_change("remove_recipe")
    return "Recipe removed." if RecipeService().remove_recipe(name) else f"Error: no saved recipe named '{name}'."


async def log_recipe_as_meal(recipe_name: str, servings: float = 1.0) -> str:
    """Log servings of a saved recipe as an eaten meal on the day the user is viewing.

    Args:
        recipe_name: name of the saved recipe
        servings: number of servings eaten
    """
    _record_change("log_recipe_as_meal")
    recipe = RecipeService().get_recipe(recipe_name)
    if recipe is None:
        return f"Error: no saved recipe named '{recipe_name}'."
    meal = _nutrition().log_recipe(recipe, _context.get().day, servings)
    return f"Logged {servings:g} serving(s) of '{recipe.name}' (meal id {meal.id})."


class TargetMacrosSchema(BaseModel):
    calories: float | None = Field(default=None, description="Daily target calories in kcal")
    protein_g: float | None = Field(default=None, description="Daily target protein in grams")
    carbs_g: float | None = Field(default=None, description="Daily target carbohydrates in grams")
    fat_g: float | None = Field(default=None, description="Daily target fat in grams")

    @classmethod
    def from_macro_profile(cls, profile: MacroProfile) -> "TargetMacrosSchema":
        return cls(
            calories=profile.calories,
            protein_g=profile.protein,
            carbs_g=profile.carbs,
            fat_g=profile.fat,
        )


async def get_target_macros() -> TargetMacrosSchema:
    """Returns the user's daily target nutritional macros (calories in kcal, protein in grams, carbs in grams, fat in grams)."""
    return TargetMacrosSchema.from_macro_profile(_nutrition().get_targets())


async def set_target_macros(
    target: TargetMacrosSchema
) -> str:
    """Set or update the user's daily target nutritional macros. Any omitted/unspecified macro parameters will keep their current target values."""
    _record_change("set_target_macros")
    service = _nutrition()
    current = service.get_targets()
    saved = service.set_targets(MacroProfile(
        calories=current.calories if target.calories is None else target.calories,
        protein=current.protein if target.protein_g is None else target.protein_g,
        carbs=current.carbs if target.carbs_g is None else target.carbs_g,
        fat=current.fat if target.fat_g is None else target.fat_g,
    ))
    return (
        f"Daily target macros successfully updated (minimums: 500 kcal, 10g protein, 10g carbs, 5g fat): "
        f"Calories: {round(saved.calories)} kcal, "
        f"Protein: {round(saved.protein)}g, "
        f"Carbs: {round(saved.carbs)}g, "
        f"Fat: {round(saved.fat)}g"
    )


# Retry each HTTP request on transient errors (overload, rate limit). This happens per
# request, so it is safe even in the middle of automatic function calling: tools that
# already ran are not run again.
_RETRY_OPTIONS = types.HttpRetryOptions(
    attempts=4,
    initial_delay=2.0,
    max_delay=12.0,
    http_status_codes=[429, 500, 503, 504],
)
client = genai.Client(
    http_options=types.HttpOptions(retry_options=_RETRY_OPTIONS, timeout=30_000)
)
# Conversations by chat key, usually the user id
_chats: dict[str, genai.chats.AsyncChat] = {}

SYS_PROMPT = """You are a helpful nutrition and fitness assistant.
- When the user states what they ate, calculate macros accurately and call add_meals immediately. Specify amount and unit (g, dkg, kg, ml, dl, l, serving).
- When the user describes a workout or exercise they did, estimate the calories burned from the activity, duration and intensity, and call add_workouts. For strength training list every exercise with its sets, reps and weight in kg; for cardio include the distance in km. Use get_workouts, update_workout and remove_workout to view or change logged workouts. Burned calories are added to the user's daily calorie budget.
- When the user tells you body measurements (circumferences like waist, hips, thigh, upper arm), call log_body_measurements with the values in cm (convert inches). Map left/right to e.g. "Thigh (L)"; "leg biceps" means the thigh. Use get_body_measurements to answer questions about their progress.
- When the user asks to create or save a recipe, calculate all ingredients with their amounts, units, and macros per 1 unit, write clear step-by-step instructions, and call add_recipe. Recipes are uniquely identified by their name.
- When the user asks about their saved recipes or meals, call get_recipes or get_meals.
- When the user asks to update or remove meals or recipes, use update_meal, remove_meal, update_recipe, or remove_recipe (recipes are identified by name).
- When the user asks to log a saved recipe as a meal, call log_recipe_as_meal with the recipe name.
- When the user asks about their daily target macros or calorie/macro goals, call get_target_macros.
- When the user asks to set, update, or adjust their daily target macros (calories, protein, carbs, fat), call set_target_macros.
- Be concise, accurate with macros, and helpful."""

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
# Comma separated models tried in order when the primary one is overloaded
GEMINI_FALLBACK_MODELS = [
    m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-flash-lite-latest").split(",") if m.strip()
]

_OVERLOAD_CODES = {429, 500, 503, 504}


class AgentUnavailableError(Exception):
    """The AI could not answer. The message is meant to be shown to the user."""


def _is_overload(e: errors.APIError) -> bool:
    return e.code in _OVERLOAD_CODES


def _is_daily_quota(e: errors.APIError) -> bool:
    return e.code == 429 and "PerDay" in str(e.details)


def _user_message(e: errors.APIError, changes: list[str]) -> str:
    if _is_daily_quota(e):
        msg = "The daily AI quota is used up, please try again tomorrow."
    elif e.code == 429:
        msg = "The AI is getting too many requests right now. Please wait a minute and try again."
    elif _is_overload(e):
        msg = "The AI model is overloaded at the moment. Please try again in a few minutes."
    else:
        msg = f"The AI request failed ({e.code} {e.status or ''}).".replace(" )", ")")
    if changes:
        done = ", ".join(sorted(set(changes)))
        msg += f" Note: some changes may already have been saved before the error ({done}), please check them before resending."
    return msg


def _create_chat(model: str = GEMINI_MODEL, history: list[types.Content] | None = None) -> genai.chats.AsyncChat:
    return client.aio.chats.create(
        model=model,
        history=history,
        config={
            "tools": [
                get_meals,
                add_meals,
                update_meal,
                remove_meal,
                get_workouts,
                add_workouts,
                update_workout,
                remove_workout,
                get_body_measurements,
                log_body_measurements,
                remove_body_measurement,
                get_recipes,
                add_recipe,
                update_recipe,
                remove_recipe,
                log_recipe_as_meal,
                get_target_macros,
                set_target_macros,
            ],
            "system_instruction": SYS_PROMPT,
        },
    )


def reset_chat(chat_key: str):
    _chats.pop(chat_key, None)


async def send_prompt(user_id: str, day: date, prompt: str, image_path="", chat_key: str = "") -> str:
    """Sends the prompt to a conversation, tools act on user_id's data for the given day.

    chat_key picks the conversation, it defaults to user_id.
    """
    chat_key = chat_key or user_id
    chat = _chats.get(chat_key)
    if chat is None:
        chat = _chats[chat_key] = _create_chat()
    content = prompt
    if image_path:
        img = Image.open(image_path)
        content = [img, prompt]
    ctx = AgentContext(user_id=user_id, day=day)
    token = _context.set(ctx)
    try:
        models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
        for i, model in enumerate(models):
            if i > 0:
                # Continue the same conversation on the next model
                chat = _chats[chat_key] = _create_chat(model, chat.get_history(curated=True))
            try:
                response = await chat.send_message(content)  # type: ignore
                return response.text or ""
            except errors.APIError as e:
                logger.warning("Gemini %s failed: %s %s", model, e.code, e.status)
                # Resending would repeat tools that already changed data, and a daily
                # quota is not fixed by switching models in the same project. A retired
                # or unknown model (404) is skipped in favour of the next one.
                last = i == len(models) - 1
                can_switch = (_is_overload(e) and not _is_daily_quota(e)) or e.code == 404
                if last or not can_switch or ctx.changes:
                    raise AgentUnavailableError(_user_message(e, ctx.changes)) from e
        raise AssertionError("unreachable")
    finally:
        _context.reset(token)
