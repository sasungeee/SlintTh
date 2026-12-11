"""Generate the annotated TOML reference from SlintTh's prepared widget bindings."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
import re
import tomllib

from widgets import NAMES

ROOT = Path(__file__).resolve().parents[1]

# Values in this table are starter choices, not constraints on application layout.
OPTIONS = {
    "radius": ("10", "Скругление рамок, 0…256 логических пикселей."),
    "border-width": ("1", "Толщина обводки, 0…8 px."),
    "cursor-width": ("1", "Ширина текстового курсора, 1…6 px (настройка окна)."),
    "font-family": ('"Sans Serif"', "Семейство установленного шрифта; пустая строка выбирает системный шрифт."),
    "font-size": ("16", "Базовый размер шрифта, 6…64 логических px."),
    "font-weight": ("400", "Насыщенность, 100…1000; 400 — обычный, 700 — жирный."),
    "font-italic": ("false", "Курсив подписей и полей ввода: true или false."),
    "letter-spacing": ("0", "Межбуквенный интервал подписей и полей ввода, от −1 до 8 px."),
    "state-feedback": ("true", "Оформление при наведении и нажатии. false пропускает это визуальное состояние; управляющее действие сохраняется."),
    "slider-track-thickness": ("4", "Толщина дорожки слайдера, 1…12 px."),
    "switch-slide": ("false", "Плавный ход кружка при переключении; время и кривая задаются через Switch.animate-x."),
    "switch-thumb-inset": ("4", "Отступ кружка от края переключателя, 0…8 px."),
    "spinner-stroke-width": ("3", "Толщина линии кругового индикатора, 1…8 px."),
    "thumb-size": ("12", "Диаметр кружка Slider и Switch в покое, 6…16 px."),
    "thumb-hover-growth": ("0", "Прибавка к диаметру при наведении, 0…4 px."),
    "thumb-press-width": ("0", "Прибавка к ширине при нажатии, −6…6 px. Ноль сохраняет ширину в покое."),
    "thumb-press-height": ("0", "Прибавка к высоте при нажатии, −6…6 px. Итог по каждой оси ограничен 4…20 px."),
    "animations": ("true", "Включить переходы; false применяет значение состояния мгновенно."),
    "speed": ("1.0", "Множитель скорости, 0.05…20; 2.0 вдвое быстрее."),
    "duration": ("180", "Длительность перехода до учёта скорости, 0…10000 мс."),
    "curve": ("[0.25, 0.1, 0.25, 1.0]", "Кубическая Безье [x1,y1,x2,y2]: x в 0…1, y в −4…4; линейная [0,0,1,1]."),
}

TAB_OPTIONS = {
    "tab-detached": ("true", "Замкнуть контур и скруглить нижние углы. По умолчанию false."),
    "selected-radius": ("16", "Радиус выбранной вкладки, 0…256 px. Наследует radius."),
    "inactive-radius": ("16", "Радиус остальных вкладок, 0…256 px. Наследует radius."),
    "selected-border-width": ("1", "Толщина контура выбранной вкладки, 0…8 px. По умолчанию 1."),
    "inactive-border-width": ("0", "Толщина контура остальных вкладок, 0…8 px. По умолчанию 0."),
    "tab-inset-x": ("3", "Боковой отступ фона с каждой стороны, 0…8 px. По умолчанию 0."),
    "tab-inset-y": ("2", "Отступ фона сверху, а при tab-detached также снизу, 0…8 px. По умолчанию 1."),
    "tab-divider-width": ("0", "Толщина разделителя между вкладками, 0…8 px. По умолчанию 2."),
    "tab-baseline-width": ("0", "Толщина нижней линии невыбранных вкладок, 0…8 px. По умолчанию 1."),
}

ROLE_NAMES = """
background|Фон окна
foreground|Основной текст
alternate-background|Чередующийся фон строки
alternate-foreground|Текст на чередующемся фоне
control-background|Фон элемента управления
control-foreground|Подпись элемента управления
accent-background|Акцентная заливка
accent-foreground|Текст и значки поверх акцента
selection-background|Фон выделения текста
selection-foreground|Выделенный текст
border|Общая граница
secondary-accent-background|Вторичный акцент при наведении
tertiary-accent-background|Акцент при нажатии
accent-disabled|Недоступный акцент
accent-control-border|Контур акцентного элемента
control-border|Контур обычного элемента
text-accent-foreground-secondary|Вторичная подпись на акценте
text-accent-foreground-disabled|Недоступная подпись на акценте
text-secondary|Вторичный текст
text-tertiary|Третичный текст
text-disabled|Недоступный текст
text-control-border|Рамка текстового поля
control-secondary|Вторичный фон элемента
control-tertiary|Фон нажатого элемента
control-disabled|Фон недоступного элемента
control-alt-secondary|Альтернативная вторичная заливка
control-alt-tertiary|Альтернативная третичная заливка
control-alt-quaternary|Альтернативная заливка при нажатии
control-alt-disabled|Альтернативная недоступная заливка
control-strong-stroke|Контрастный штрих
control-strong-stroke-disabled|Контрастный штрих недоступного элемента
control-solid|Непрозрачная заливка
circle-border|Обводка кружка
control-input-active|Фон активного поля ввода
focus-stroke-inner|Внутренняя обводка фокуса
focus-stroke-outer|Внешняя обводка фокуса
control-background-stroke-flyout|Граница всплывающей панели
sub-title-secondary|Вторичная заливка заголовка
sub-title-tertiary|Третичная заливка заголовка
shadow|Тень
subtle|Ненавязчивая заливка
subtle-secondary|Вторичная ненавязчивая заливка
subtle-tertiary|Третичная ненавязчивая заливка
divider|Разделитель
layer-on-mica-base-alt|Основной слой поверхности
layer-on-mica-base-alt-secondary|Вторичный слой поверхности
card-stroke|Контур карточки
state|Основной слой состояния
state-secondary|Вторичный слой состояния
"""
LABELS = dict(line.split("|") for line in ROLE_NAMES.strip().splitlines())
PALETTES = {
    "light": ["#faf9f6", "#202328", "#f2efea", "#202328", "#315fa2", "#ffffff", "#30364266"],
    "dark": ["#17191e", "#eaeef4", "#292d35", "#eaeef4", "#9ac2ff", "#15263b", "#c6d0dd66"],
}
ACTIVE_ROLES = ["background", "foreground", "control-background", "control-foreground",
                "accent-background", "accent-foreground", "border"]


def bindings(directory):
    """Collect literal role and scope names from each generated widget."""
    scopes = defaultdict(set)
    expr = r'(?:\(root.theme-scope \+ "\.([\w-]+)"\)|root.theme-scope|"([\w.-]+)")'
    for path in sorted(directory.glob("*.slint")):
        if path.stem in ("styling", "theme", "style-base"):
            continue
        scope = NAMES.get(path.stem, path.stem)
        for line in path.read_text().splitlines():
            default = re.search(r'theme-scope: "([\w-]+)"', line)
            if default and "property <string>" in line:
                scope = default[1]
            for m in re.finditer(r'SlintTh\.paint\(' + expr + r', "([\w-]+)"', line):
                scopes[m[2] or scope + ("." + m[1] if m[1] else "")].add(m[3])
            for m in re.finditer(r'theme-number\(' + expr + r' \+ "/([\w-]+)"', line):
                scopes[m[2] or scope + ("." + m[1] if m[1] else "")].add(m[3])
            for name, key in re.findall(r'theme-number\("(?:local:)?([\w-]+)/([\w-]+)"', line):
                scopes[name].add(key)
            for name in re.findall(r'theme-font-family\("([\w-]+)"\)', line):
                scopes[name].add("font-family")
            if "SlintTh.motion(root.theme-scope)" in line:
                scopes[scope].update(("speed", "animations"))
            anim = re.search(r'animate ([\w-]+) \{ duration: .*?SlintTh.timing\(', line)
            if anim:
                scopes[scope + ".animate-" + anim[1]].update(("speed", "duration", "curve", "animations"))
    # StandardButton delegates its visuals to Button under its own scope.
    for key, values in list(scopes.items()):
        if key.split(".")[0] == "Button":
            scopes[key.replace("Button", "StandardButton", 1)].update(v for v in values if not v.startswith("font-") and v != "letter-spacing")
    # StandardListView forwards its scope to each ListItem row.
    for key, values in list(scopes.items()):
        if key.split(".")[0] == "ScrollView":
            for alias in ("ListView", "StandardListView"):
                scopes[key.replace("ScrollView", alias, 1)].update(
                    v for v in values if not v.startswith("font-") and v != "letter-spacing")
        if key.split(".")[0] == "ListItem":
            scopes[key.replace("ListItem", "StandardListView", 1)].update(v for v in values if not v.startswith("font-") and v != "letter-spacing")
    return scopes


def render(widgets):
    roles = re.findall(r'out property <brush> ([\w-]+): (.*?);', (widgets / "fluent/styling.slint").read_text())
    assert {name for name, _ in roles} == LABELS.keys()
    lines = [
        "# SlintTh 1.18.1 · ~/.config/SlintTh/config.toml · UTF-8",
        "# Применяется при следующем запуске. Активны только настройки для всех виджетов.",
        "# Цвета записываются как #RRGGBB или #RRGGBBAA (альфа в конце).",
        "# Закомментированные значения — примеры. Встроенная палитра также использует градиенты",
        "# и вычисляемые оттенки. Включение цветовой строки заменяет соответствующую кисть однотонной.",
        'mode = "auto"  # auto — GSettings в Linux; light — светлая; dark — тёмная.',
        "", "[global]",
    ]
    for key, (value, meaning) in OPTIONS.items():
        lines.append(f"{key} = {value}  # {meaning}")
    for mode, colors in PALETTES.items():
        lines.extend(("", f"[{mode}.global]"))
        active = dict(zip(ACTIVE_ROLES, colors))
        for key, default in roles:
            samples = re.findall(r'#[0-9a-fA-F]{6,8}', default)
            example = (samples[0 if mode == "dark" else -1] if samples else
                       "#00000000" if default == "transparent" else active["accent-background"])
            prefix = "" if key in active else "# "
            lines.append(f'{prefix}{key} = "{active.get(key, example)}"  # {LABELS[key]}.')
    lines += ["", "# Локальные примеры. Раскомментируйте заголовок нужной секции и нужные ключи.",
              "# Приоритет: экземпляр в состоянии → экземпляр → тип в состоянии → тип → global.",
              "# light или dark перед widgets/instances ограничивает секцию выбранным режимом.",
              "# state-* задаёт свойство указанной части прямо в состоянии и перекрывает цвет роли.",
              "# Вложенные компоненты могут иметь собственную секцию (например, ScrollView).",
              "# Контейнеры без собственных рисуемых частей используют оформление дочерних виджетов."]
    for scope, keys in sorted(bindings(widgets / "SlintTh").items()):
        keys = keys - {"has-curve"}
        if not keys:
            continue
        lines.extend(("", f"# [widgets.{scope}]"))
        for key in sorted(keys):
            if key in OPTIONS:
                value, desc = OPTIONS[key]
            elif key in TAB_OPTIONS:
                value, desc = TAB_OPTIONS[key]
            elif key == "inactive-background":
                value, desc = '"#334155"', "Фон невыбранной вкладки без наведения. По умолчанию прозрачный."
            elif key.endswith("opacity"):
                value, desc = "1.0", "Непрозрачность этой части, 0…1."
            elif key.startswith("state-") and key.endswith(("width", "height", "size")):
                value, desc = "2", "Размер этой части в данном состоянии, 0…24 px."
            else:
                value, desc = '"#4886be"', LABELS.get(key, "Цвет указанной части в этом состоянии") + "."
            lines.append(f"# {key} = {value}  # {desc}")
    lines += ["", "# [dark.widgets.Button.hover]", '# control-secondary = "#36445a"  # Только тёмный режим.',
              "", '# Для Button { theme-scope: "Button#save"; }', "# [instances.save]",
              "# radius = 12  # Только эта кнопка.", "# [instances.save.pressed]",
              '# state-i-background-background = "#284868"  # Заливка при нажатии.', ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    russian = render(ROOT / "build/sdk/i-slint-compiler/widgets")
    catalog = json.loads((ROOT / "tools/config_comments.en.json").read_text())
    translated = []
    for line in russian.splitlines():
        if re.search("[А-Яа-яЁё]", line):
            prefix, separator, comment = line.partition("  # ")
            if not separator:
                prefix, separator, comment = line.partition("# ")
            line = prefix + separator + catalog[comment]
        translated.append(line)
    english = "\n".join(translated) + "\n"
    assert tomllib.loads(english) == tomllib.loads(russian)
    assert set(tomllib.loads(english)) == {"mode", "global", "light", "dark"}
    for name, content in [("config.toml", english), ("config.ru.toml", russian)]:
        output = ROOT / "examples" / name
        if args.check:
            if content != output.read_text():
                raise SystemExit(f"Regenerate {name} with python3 tools/config_reference.py")
        else:
            output.write_text(content)
