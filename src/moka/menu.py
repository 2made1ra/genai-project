import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class MilkChoiceRequired(ValueError):
    pass


class MilkOptions(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    surcharges_cents: dict[str, Annotated[int, Field(ge=0)]]


class MenuCategory(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    milk_choice: bool
    prices_cents: dict[str, Annotated[int, Field(gt=0)]]


class Menu(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    milk: MilkOptions
    categories: dict[str, MenuCategory]

    @model_validator(mode="after")
    def validate_drink_names(self) -> Self:
        """Require each drink key to appear in only one menu category."""
        names: set[str] = set()
        for category in self.categories.values():
            for drink in category.prices_cents:
                if drink in names:
                    raise ValueError(f"Duplicate drink name: {drink!r}")
                names.add(drink)
        return self

    def resolve_drink(
        self, drink: str, milk: str | None = None
    ) -> tuple[str | None, int]:
        """Return the selected milk and unit price in USD cents."""
        for category in self.categories.values():
            if drink not in category.prices_cents:
                continue

            price = category.prices_cents[drink]
            if not category.milk_choice:
                if milk is not None:
                    raise ValueError(f"Milk choice is unavailable for {drink!r}")
                return None, price

            if milk is None:
                raise MilkChoiceRequired(f"Milk choice is required for {drink!r}")
            if milk not in self.milk.surcharges_cents:
                raise ValueError(f"Unknown milk option: {milk!r}")
            return milk, price + self.milk.surcharges_cents[milk]

        raise ValueError(f"Unknown drink: {drink!r}")


DisplayLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class MenuLabels(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    categories: dict[str, DisplayLabel]
    drinks: dict[str, DisplayLabel]
    milk: dict[str, DisplayLabel]


def _load_yaml(path: Path) -> object:
    """Read a UTF-8 YAML file and report invalid YAML with its path."""
    with path.open(encoding="utf-8") as stream:
        try:
            return yaml.safe_load(stream)
        except yaml.YAMLError:
            raise ValueError(f"Invalid YAML in {path}") from None


def _validate_labels(group: str, labels: dict[str, str], expected: set[str]) -> None:
    """Require one Russian label per menu key and reject case-insensitive duplicates."""
    missing = expected - labels.keys()
    unknown = labels.keys() - expected
    if missing or unknown:
        raise ValueError(
            f"Invalid {group} labels: missing {sorted(missing)}, "
            f"unknown {sorted(unknown)}"
        )

    seen: set[str] = set()
    for label in labels.values():
        normalized = label.casefold()
        if normalized in seen:
            raise ValueError(f"Duplicate {group} display label: {label!r}")
        seen.add(normalized)


@lru_cache(maxsize=1)
def load_menu(
    path: Path = Path("config/menu.yaml"),
    labels_path: Path = Path("config/menu.ru.yaml"),
) -> tuple[Menu, MenuLabels]:
    """Load and cache the validated menu and its matching Russian labels."""
    menu = Menu.model_validate(_load_yaml(path))
    labels = MenuLabels.model_validate(_load_yaml(labels_path))
    drinks = {
        drink for category in menu.categories.values() for drink in category.prices_cents
    }

    _validate_labels("category", labels.categories, set(menu.categories))
    _validate_labels("drink", labels.drinks, drinks)
    _validate_labels("milk", labels.milk, set(menu.milk.surcharges_cents))
    return menu, labels


def serialize_menu(menu: Menu, labels: MenuLabels) -> str:
    """Encode the USD menu and Russian labels as JSON for the model."""
    return json.dumps(
        {
            "currency": "USD",
            "menu": menu.model_dump(),
            "labels_ru": labels.model_dump(),
        },
        ensure_ascii=False,
    )
