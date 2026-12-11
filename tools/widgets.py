"""Retain Slint's widget implementations and bind their visual values to SlintTh."""
import re
import shutil
from pathlib import Path

NAMES = {
    "radiogroup": "RadioGroup", "tableview": "StandardTableView",
    "datepicker": "DatePickerPopup", "time-picker": "TimePickerPopup",
    "components": "ListItem", "menu": "Menu", "internal-components": "Picker",
    "spinner-base": "Spinner", "about-slint": "AboutSlint",
    "lineedit-base": "LineEdit", "textedit-base": "TextEdit", "spinbox-base": "SpinBox",
    "datepicker_base": "DatePickerPopup", "time-picker-base": "TimePickerPopup",
    "tooltip-base": "ToolTip", "color-scheme": "Palette",
}
NAMES.update({s.lower(): s for s in """
Button CheckBox ComboBox GroupBox LineEdit ProgressIndicator ScrollView Slider
SpinBox Spinner Switch TabWidget TextEdit
""".split()})

HELPERS = '''
export global SlintTh {
    pure public function paint(scope: string, role: string, base: brush) -> brush {
        let rgb = SlintInternal.theme-number(scope + "/" + role + "-rgb", -1);
        if (rgb < 0) { return base; }
        let alpha = SlintInternal.theme-number(scope + "/" + role + "-alpha", 255);
        return rgba(floor(rgb / 65536), mod(floor(rgb / 256), 256), mod(rgb, 256), alpha / 255);
    }
    pure public function motion(scope: string) -> float {
        return SlintInternal.theme-number(scope + "/animations", 1)
            * SlintInternal.theme-number(scope + "/speed", 1);
    }
    pure public function timing(scope: string, base: float) -> duration {
        let speed = motion(scope);
        return speed > 0 ? min(10000, SlintInternal.theme-number(scope + "/duration", base) / speed) * 1ms : 0ms;
    }
}
'''


def bind(source, name):
    if name == "tabwidget":
        idle = "FluentPalette.layer-on-mica-base-alt-secondary : transparent;"
        assert source.count(idle) == 1
        source = source.replace(idle, 'FluentPalette.layer-on-mica-base-alt-secondary : SlintTh.paint(root.theme-scope, "inactive-background", transparent);')
        geometry = """            y: 1px;
            width: 100%;
            height: parent.height + self.border-radius;
            border-radius: 7px;
            border-width: root.is-current ? 1px : 0px;"""
        assert source.count(geometry) == 1
        source = source.replace(geometry, """            private property <bool> detached: SlintInternal.theme-number(root.theme-scope + "/tab-detached", 0) > 0;
            private property <length> base-radius: SlintInternal.theme-number(root.theme-scope + "/radius", 7) * 1px;
            x: SlintInternal.theme-number(root.theme-scope + "/tab-inset-x", 0) * 1px;
            y: SlintInternal.theme-number(root.theme-scope + "/tab-inset-y", 1) * 1px;
            width: parent.width - 2 * self.x;
            height: self.detached ? parent.height - 2 * self.y : parent.height + self.border-radius;
            border-radius: root.is-current ? SlintInternal.theme-number(root.theme-scope + "/selected-radius", self.base-radius / 1px) * 1px : SlintInternal.theme-number(root.theme-scope + "/inactive-radius", self.base-radius / 1px) * 1px;
            border-width: root.is-current ? SlintInternal.theme-number(root.theme-scope + "/selected-border-width", 1) * 1px : SlintInternal.theme-number(root.theme-scope + "/inactive-border-width", 0) * 1px;""")
        source = source.replace("width: 2px;", 'width: SlintInternal.theme-number(root.theme-scope + "/tab-divider-width", 2) * 1px;')
        source = source.replace("height: 1px;", 'height: SlintInternal.theme-number(root.theme-scope + "/tab-baseline-width", 1) * 1px;')
    if name == "slider":
        source = source.replace("base.handle-pressed || base.has-focus", "base.handle-pressed")
        source = source.replace("thumb-inner.width: 10px;", "thumb-inner.width: 10px;\n            thumb-inner.height: 10px;")
        source = source.replace("    ]\n", """        focused when base.has-focus : {
            thumb.border-color: FluentPalette.focus-stroke-outer;
        }
    ]
""", 1)
    scope = NAMES.get(name, name)
    lines = []
    helpers = {"FocusBorder", "MenuBorder", "ListItem", "SpinnerBase"}
    if name in NAMES:
        helpers.update(re.findall(r'^component ([\w-]+)[^{]*\{\s*$', source, re.M))

    state = None
    local_scope = False
    for line in source.splitlines():
        component = re.match(r'(?:export )?component ([\w-]+)[^{]*\{\s*$', line)
        if component:
            local_scope = name in NAMES and name not in ("lineedit-base", "textedit-base", "spinbox-base", "datepicker_base", "time-picker-base") and name not in ("color-scheme", "about-slint") and "inherits FluentTabBarBase" not in line
            if local_scope:
                default_scope = "RadioButton" if component[1] == "RadioButtonImpl" else scope
                lines.extend([line, f'    in property <string> theme-scope: "{default_scope}";'])
                continue
        elif line == "}":
            local_scope = False
        start = re.match(r'(\s*)([\w-]+) when .+?:\s*\{\s*$', line)
        if start:
            state = (start[1], start[2])
        if state and line.startswith(state[0] + "}"):
            state = None
        key = '"' + scope + ("." + state[1] if state else "") + '"'
        base = 'root.theme-scope' if local_scope else f'"{scope}"'
        if local_scope:
            key = f'({base} + ".{state[1]}")' if state else base
        if start and state[1] in ("hover", "pressed"):
            line = re.sub(r' when (.+?)\s*:\s*\{$', lambda m:
                f' when ({m[1].strip()}) && SlintInternal.theme-number({key} + "/state-feedback", 1) > 0 : {{', line)
        if name == "slider":
            line = line.replace("base.vertical ? 4px :", 'base.vertical ? root.track-thickness :')
            line = line.replace("parent.height - thumb.height : 4px", "parent.height - thumb.height : root.track-thickness")
        if name == "switch":
            line = line.replace("parent.width - self.width - 4px : 4px", "parent.width - self.width - root.thumb-inset : root.thumb-inset")
        if name == "spinner":
            line = line.replace("stroke-width: 3px;", 'stroke-width: SlintInternal.theme-number(root.theme-scope + "/spinner-stroke-width", 3) * 1px;')
        if name in ("slider", "switch"):
            thumb = "thumb-inner" if name == "slider" else "thumb"
            if state and state[1] in ("hover", "pressed"):
                for dim in ("width", "height"):
                    token = "thumb-hover-growth" if state[1] == "hover" else f"thumb-press-{dim}"
                    line = re.sub(rf'({thumb}\.{dim}: )\d+px;', lambda m:
                        f'{m[1]}clamp(root.thumb-size + SlintInternal.theme-number({key} + "/{token}", 0) * 1px, 4px, 20px);', line)
            if line.strip() == "width: 12px;":
                line = line.replace("12px", "root.thumb-size")
        line = re.sub(r'FluentPalette\.([\w-]+)', lambda m: (
            f'SlintTh.paint({key}, "{m[1]}", {m[0]})' if m[1] not in
            ("color-scheme", "dark-color-scheme") else m[0]), line)
        if state:
            # Expose the final paint separately from its palette roles. This also
            # covers literal transparent brushes and conditional expressions.
            field = re.fullmatch(r'(\s*)([\w.-]+): (.+);', line)
            if field:
                target, expr = field[2], field[3]
                prop = target.split(".")[-1]
                token = "state-" + target.replace(".", "-")
                if prop in ("background", "border-color", "text-color", "color", "colorize", "stroke"):
                    line = f'{field[1]}{target}: SlintTh.paint({key}, "{token}", {expr});'
                elif prop in ("width", "height", "size", "border-width", "opacity") and "root.thumb-size" not in expr:
                    # Keep Slint's unit inference for conditional defaults such as "1px : 0".
                    n = f'SlintInternal.theme-number({key} + "/{token}", -1)'
                    unit = "" if prop == "opacity" else " * 1px"
                    line = f'{field[1]}{target}: {n} >= 0 ? {n}{unit} : ({expr});'
        for prop, token in [("border-radius", "radius"), ("border-width", "border-width")]:
            line = re.sub(rf'({prop}: )(\d+(?:\.\d+)?)px([;,])', lambda m:
                f'{m[1]}SlintInternal.theme-number({base} + "/{token}", {m[2]}) * 1px{m[3]}', line)
        anim = re.fullmatch(r'(\s*)animate ([\w, -]+) \{ duration: (\d+)ms;(?: easing: ([\w-]+);)? \}', line)
        if anim:
            properties = anim[2].split(", ")
            if name in ("switch", "slider") and "width" in properties:
                properties.append("height")
                if name == "switch":
                    properties.append("x")
            for prop in properties:
                transition = f'({base} + ".animate-{prop}")'
                duration = f'SlintTh.timing({transition}, {anim[3]})'
                if name == "switch" and prop == "x":
                    duration = f'SlintInternal.theme-number({base} + "/switch-slide", 0) > 0 ? {duration} : 0ms'
                lines.append(f'{anim[1]}animate {prop} {{ duration: {duration}; '
                    f'easing: SlintInternal.theme-number({transition} + "/has-curve", 0) > 0 ? '
                    f'SlintInternal.theme-curve({transition}) : {anim[4] or "linear"}; }}')
            continue
        if local_scope and any(re.search(rf'\b{helper} \{{$' , line) for helper in helpers):
            line += " theme-scope: root.theme-scope;"
        if name == "progressindicator":
            line = line.replace("root.progress)) : parent.width;", 'root.progress)) : SlintTh.motion(root.theme-scope) > 0 ? parent.width : parent.width / 2;')
            line = line.replace("? 0px : -parent.width", '? 0px : SlintTh.motion(root.theme-scope) == 0 ? parent.width / 4 : -parent.width')
        if name in ("progressindicator", "spinner-base"):
            line = line.replace("animation-tick()", f'(SlintTh.motion({key}) > 0 ? animation-tick() * SlintTh.motion({key}) : 0ms)')
        lines.append(line)
    result = "\n".join(lines) + "\n"
    if "SlintTh." in result:
        result = 'import { SlintTh } from "theme.slint";\n' + result
    if name in ("slider", "switch"):
        result = result.replace("    in property <string> theme-scope:", '    in property <length> thumb-size: SlintInternal.theme-number(root.theme-scope + "/thumb-size", 12) * 1px;\n    in property <string> theme-scope:', 1)
    if name in ("slider", "switch"):
        prop, token, default = ("track-thickness", "slider-track-thickness", 4) if name == "slider" else ("thumb-inset", "switch-thumb-inset", 4)
        result = result.replace("    in property <length> thumb-size:", f'    in property <length> {prop}: SlintInternal.theme-number(root.theme-scope + "/{token}", {default}) * 1px;\n    in property <length> thumb-size:', 1)
    if name == "checkbox":
        for prop, typ, unit in [("font-size", "length", " * 1px"), ("font-weight", "int", "")]:
            result = result.replace(f"in property <{typ}> {prop};",
                f'in property <{typ}> {prop}: SlintInternal.theme-number("local:CheckBox/{prop}", 0){unit};')
    return text_defaults(result, scope)


def text_defaults(source, scope):
    # Match a direct Text or TextInput block in the pinned, indented widget sources.
    pattern = r'^(?P<i> *)(?P<head>[^/\n]*?\b(?:Text|TextInput) \{)\n(?P<body>.*?)^(?P=i)\}'
    def defaults(m):
        body = m["body"]
        indent = m["i"] + "    "
        properties = {
            "font-family": f'SlintInternal.theme-font-family("{scope}")',
            "font-italic": f'SlintInternal.theme-number("{scope}/font-italic", 0) > 0',
            "letter-spacing": f'SlintInternal.theme-number("{scope}/letter-spacing", 0) * 1px',
            "font-size": f'SlintInternal.theme-number("local:{scope}/font-size", 0) * 1px',
            "font-weight": f'SlintInternal.theme-number("local:{scope}/font-weight", 0)',
        }
        additions = "".join(f"{indent}{prop}: {expr};\n" for prop, expr in properties.items()
                            if not re.search(rf"^{indent}{prop}\s*[:<]", body, re.M))
        return m["i"] + m["head"] + "\n" + additions + body + m["i"] + "}"
    return re.sub(pattern, defaults, source, flags=re.M | re.S)


def generate(widgets: Path):
    dest = widgets / "SlintTh"
    shutil.copytree(widgets / "fluent", dest)
    for path in (widgets / "common").iterdir():
        shutil.copy2(path, dest / path.name)
    for path in dest.glob("*.slint"):
        source = path.read_text().replace("../common/", "./")
        if path.stem == "color-scheme":
            source = source.replace("SlintInternal.color-scheme",
                'SlintInternal.theme-number("dark", 0) > 0 ? ColorScheme.dark : ColorScheme.light')
        elif path.stem == "style-base":
            source = source.replace("export global StyleMetrics {", """export global StyleMetrics {
    out property <bool> slintth-font-italic: SlintInternal.theme-number("global/font-italic", 0) > 0;
    out property <length> slintth-letter-spacing: SlintInternal.theme-number("global/letter-spacing", 0) * 1px;
    out property <string> default-font-family: SlintInternal.theme-font-family("global");
    out property <length> default-font-size: SlintInternal.theme-number("global/font-size", 0) * 1px;
    out property <int> default-font-weight: SlintInternal.theme-number("global/font-weight", 0);""")
            source = source.replace("text-cursor-width: 1px", 'text-cursor-width: SlintInternal.theme-number("global/cursor-width", 1) * 1px')
        elif path.stem == "styling":
            # Resolve the global palette before using these brushes in components.
            source = re.sub(r'(out property <brush> ([\w-]+): )([^;]+);', lambda m:
                f'{m[1]}SlintTh.paint("global", "{m[2]}", {m[3]});', source)
            source = 'import { SlintTh } from "theme.slint";\n' + source
        elif path.stem not in ("style-base", "std-widgets-impl"):
            source = bind(source, path.stem)
        if path.stem == "standardbutton":
            source = source.replace("base := Button {", 'base := Button { theme-scope: "StandardButton";')
        if path.stem == "listview":
            source = source.replace("export component ListView inherits ScrollView {",
                'export component ListView inherits ScrollView {\n    theme-scope: "ListView";')
            source = source.replace("export component StandardListView inherits StandardListViewBase {",
                'export component StandardListView inherits StandardListViewBase {\n    theme-scope: "StandardListView";')
            source = source.replace("in root.model : ListItem {", "in root.model : ListItem { theme-scope: root.theme-scope;")
        if path.stem == "button":
            source = button_inputs(source)
        if path.name == "std-widgets.slint":
            source += '\nexport { SlintTh } from "theme.slint";\n'
        path.write_text(source)
    (dest / "theme.slint").write_text(HELPERS)


def button_inputs(source):
    """Keep application-supplied brushes in force across interaction states."""
    for element, prop, public in [
        ("i-background", "background", "face"),
        ("i-border", "border-color", "outline"),
    ]:
        pattern = rf'^( +){prop}: (root.primary .+?);$'
        match = re.search(pattern, source, re.M)
        assert match, public
        source = source.replace(match[0], f"{match[1]}{prop}: root.{public};")
        source = source.replace(f"{element}.{prop}:", f"root.default-{public}:")
        source = source.replace("    callback clicked;", (
            f"    private property <brush> default-{public}: {match[2]};\n"
            f"    in property <brush> {public}: root.default-{public};\n    callback clicked;"
        ))
    for prop, public in [("border-radius", "corner-radius"), ("border-width", "outline-width")]:
        match = re.search(rf'^( +){prop}: (SlintInternal.+?);$', source, re.M)
        assert match, public
        source = source.replace(match[0], f"{match[1]}{prop}: root.{public};")
        source = source.replace("    callback clicked;",
            f"    in property <length> {public}: {match[2]};\n    callback clicked;")
    return source
