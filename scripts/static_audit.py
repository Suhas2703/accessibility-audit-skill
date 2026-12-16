#!/usr/bin/env python3
"""Static accessibility scanner for JSX/TSX, Vue, Svelte, HTML and CSS.

Usage:
    static_audit.py <paths...> [--format md|json] [--fail-on error|warning]

Exit codes: 0 = done, 1 = --fail-on threshold reached, 2 = usage error.

Python 3 standard library only. The findings are leads to confirm, not proof:
see references/rules.md for what each rule flags and where it can be wrong.
"""

import argparse
import bisect
import difflib
import html
import json
import os
import re
import sys
from collections import Counter

# --------------------------------------------------------------------------
# Rules: id -> (severity, WCAG criterion, title, fix hint)
# --------------------------------------------------------------------------

RULES = {
    "A11Y001": ("error", "1.1.1", "Image has no alt attribute",
                'Add alt="what the image conveys", or alt="" if it is decorative.'),
    "A11Y002": ("error", "4.1.2", "Button has no accessible name",
                "Add visible text, or an aria-label that says what the button does."),
    "A11Y003": ("error", "2.1.1", "Link used as a button",
                'Use <button type="button"> for actions. Keep <a> for real URLs.'),
    "A11Y004": ("error", "2.1.1", "Clickable element does not work with a keyboard",
                'Use a <button>. If that is impossible, add role="button", tabIndex={0} '
                "and an Enter/Space key handler."),
    "A11Y005": ("error", "3.3.2", "Form field has no label",
                "Add a <label> linked with for/htmlFor and id, or wrap the field in a <label>."),
    "A11Y006": ("warning", "2.4.3", "Positive tabIndex",
                "Use tabIndex 0 or -1, and put the elements in the right order in the DOM."),
    "A11Y007": ("warning", "2.4.3", "autoFocus moves focus on load",
                "Remove autoFocus, unless the user just opened this view and expects it."),
    "A11Y008": ("error", "3.1.1", "Page has no language",
                'Add the page language, for example <html lang="en">.'),
    "A11Y009": ("warning", "1.3.1", "Heading level skipped",
                "Use the next heading level down, and change its size with CSS."),
    "A11Y010": ("error", "4.1.2", "aria-hidden on a focusable element",
                "Remove aria-hidden, or also take the element out of the tab order."),
    "A11Y011": ("error", "4.1.2", "iframe has no title",
                "Add a title that describes the content of the frame."),
    "A11Y012": ("error", "2.4.4", "Link has no accessible name",
                "Add link text, alt text on the image inside it, or an aria-label."),
    "A11Y013": ("error", "2.4.7", "Focus outline removed",
                "Keep the outline, or give :focus-visible a clearly visible replacement."),
    "A11Y014": ("warning", "1.2.2", "Video has no captions track",
                'Add <track kind="captions" src="..." srclang="en" label="English">.'),
    "A11Y015": ("error", "4.1.2", "Invalid ARIA attribute or role",
                "Correct the spelling, or use a native HTML element instead."),
    "A11Y016": ("error", "1.4.4", "Viewport blocks zoom",
                'Use content="width=device-width, initial-scale=1".'),
    "A11Y017": ("warning", "2.4.4", "Vague link text",
                'Say where the link goes, for example "Read more about pricing".'),
    "A11Y018": ("warning", "1.1.1", "Poor alt text",
                'Describe what the image conveys, without a file name or "image of".'),
    "A11Y019": ("warning", "1.3.5", "Personal-data field has no autocomplete",
                'Add an autocomplete token such as "email", "tel", "name" or "postal-code".'),
    "A11Y020": ("warning", "2.4.2", "Page has no title",
                "Add a short, unique <title> that describes the page."),
}

EXTENSIONS = {".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte",
              ".html", ".htm", ".css", ".scss"}
SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "coverage",
             "__tests__", "__mocks__", "__snapshots__", ".storybook"}
SKIP_FILE = re.compile(r"\.d\.ts$|\.min\.(js|css)$|[.\-_](test|tests|spec|stories|story)\.\w+$", re.I)
SKILL_DIR = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# WAI-ARIA 1.2: all states and properties, including deprecated global uses.
ARIA_ATTRS = {"aria-" + a for a in """
activedescendant atomic autocomplete busy checked colcount colindex colspan
controls current describedby details disabled dropeffect errormessage expanded
flowto grabbed haspopup hidden invalid keyshortcuts label labelledby level live
modal multiline multiselectable orientation owns placeholder posinset pressed
readonly relevant required roledescription rowcount rowindex rowspan selected
setsize sort valuemax valuemin valuenow valuetext""".split()}

# WAI-ARIA 1.2: all non-abstract roles.
ARIA_ROLES = set("""
alert alertdialog application article banner blockquote button caption cell
checkbox code columnheader combobox complementary contentinfo definition
deletion dialog directory document emphasis feed figure form generic grid
gridcell group heading img insertion link list listbox listitem log main
marquee math menu menubar menuitem menuitemcheckbox menuitemradio meter
navigation none note option paragraph presentation progressbar radio radiogroup
region row rowgroup rowheader scrollbar search searchbox separator slider
spinbutton status strong subscript superscript switch tab table tablist
tabpanel term textbox time timer toolbar tooltip tree treegrid treeitem""".split())

ABSTRACT_ROLES = set("""command composite input landmark range roletype section
sectionhead select structure widget window""".split())

# Draft ARIA 1.3 names: still reported, but with a more accurate explanation.
ARIA_13 = {"aria-description", "aria-braillelabel", "aria-brailleroledescription",
           "aria-colindextext", "aria-rowindextext",
           "image", "mark", "comment", "suggestion", "sectionheader", "sectionfooter"}

INTERACTIVE_ROLES = set("""button link checkbox radio switch tab option menuitem
menuitemcheckbox menuitemradio treeitem textbox searchbox combobox listbox
slider spinbutton gridcell scrollbar""".split())

NON_INTERACTIVE_TAGS = set("""div span li ul ol dl dt dd p section article header
footer main nav aside table thead tbody tfoot tr td th img svg g path figure
figcaption h1 h2 h3 h4 h5 h6 i b em strong small pre code blockquote""".split())

VOID_TAGS = set("""area base br col embed hr img input link meta param source
track wbr""".split())
AUTO_CLOSE = {"li", "option", "tr", "td", "th", "dt", "dd", "p"}
RAW_TEXT_TAGS = {"script", "style", "textarea", "title"}

LINK_COMPONENTS = {"Link", "NavLink", "NextLink", "RouterLink", "NuxtLink",
                   "router-link", "nuxt-link"}

VAGUE_LINK_TEXT = {"click here", "read more", "learn more", "here", "more"}
# Attributes that fill an element with content the scanner cannot see.
CONTENT_ATTRS = ("dangerouslysetinnerhtml", "innerhtml", "textcontent",
                 "innertext", "v-html", "v-text", "x-text", "x-html", "children")


# --------------------------------------------------------------------------
# Document model
# --------------------------------------------------------------------------

class Attr:
    """value is the literal string, or None when it is only known at runtime."""
    __slots__ = ("name", "raw_name", "value", "raw")

    def __init__(self, name, raw_name, value, raw):
        self.name, self.raw_name, self.value, self.raw = name, raw_name, value, raw


class Element:
    def __init__(self, name, start, parent, lowercase=False):
        self.name = name
        self.start = start
        self.end = start
        self.parent = parent
        self.attrs = {}
        self.spread = False      # {...props}, v-bind="obj": attributes unknown
        self.children = []       # str | Element | Expr
        self.in_attrs = []       # elements used inside attribute values
        short = re.sub(r"^(motion|m|animated|styled)\.(?=[a-z])", "", name)
        if lowercase:
            short = short.lower()
        native = re.fullmatch(r"[a-z][a-z0-9]*", short)
        self.tag = short if native else None    # None means "component"

    def get(self, name):
        """Literal value of an attribute, or None if missing or dynamic."""
        attr = self.attrs.get(name)
        return attr.value if attr else None

    def has(self, name):
        return name in self.attrs

    def filled(self, name):
        """True if the attribute is dynamic or a non-blank literal."""
        attr = self.attrs.get(name)
        return bool(attr) and (attr.value is None or bool(attr.value.strip()))

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def descendants(self):
        for child in self.children:
            if isinstance(child, Element):
                yield child
                yield from child.descendants()
            elif isinstance(child, Expr):
                for node in child.nodes:
                    yield node
                    yield from node.descendants()


class Expr:
    """A {expression} or {{ interpolation }} between tags."""
    def __init__(self, raw="", silent=False):
        self.raw = raw
        self.nodes = []
        self.silent = silent     # renders nothing itself, e.g. {#if x}


DYNAMIC = object()
ABSENT = object()


def literal(raw):
    """Evaluate a simple JS literal to a string; else DYNAMIC or ABSENT."""
    raw = re.sub(r"/\*.*?\*/", "", raw, flags=re.S).strip()
    if raw in ("undefined", "null"):
        return ABSENT
    if raw in ("true", "false") or re.fullmatch(r"-?\d+(\.\d+)?", raw):
        return raw
    match = re.fullmatch(r"(['\"`])((?:\\.|(?!\1)[^\\])*)\1", raw, re.S)
    if match and not (match.group(1) == "`" and "${" in raw):
        return match.group(2)
    return DYNAMIC


# --------------------------------------------------------------------------
# Tokenizer / parser
# --------------------------------------------------------------------------

JS_WORD = re.compile(r"[\w$]+")
JSX_NAME = re.compile(r"[A-Za-z_$][\w$.:-]*")
JSX_CLOSE = re.compile(r"</\s*([\w$.:-]*)\s*>")
HTML_NAME = re.compile(r"[A-Za-z][^\s/>]*")
HTML_ATTR = re.compile(r"[^\s=>/]+")
KEYWORDS = {"return", "default", "case", "yield", "await", "else", "do",
            "typeof", "in", "of", "void", "delete", "throw"}
CSS_TEMPLATE_TAG = re.compile(
    r"(?:\bstyled\b[^;`{}]{0,120}|\bcss|\bcreateGlobalStyle|\binjectGlobal)\s*(?:<[^`]*>)?\s*$")


class Parser:
    """Turns source text into a flat, ordered list of linked Elements."""

    def __init__(self, text, kind):
        self.t = text
        self.n = len(text)
        self.kind = kind             # jsx | ts | vue | svelte | html
        self.jsx = kind == "jsx"
        self.elements = []
        self.comments = []           # (start, end) of JS comments
        self.css = []                # (start, end, allow_line_comments)

    def parse(self):
        if self.kind in ("jsx", "ts"):
            self.code(0, None, [], False)
        else:
            self.markup()
        return self

    # ---- JavaScript ------------------------------------------------------

    def code(self, i, parent, sink, stop):
        """Scan JS from i, collecting JSX into sink.

        With stop=True, return the index of the unmatched closing brace.
        """
        t, n, depth, last = self.t, self.n, 0, ""
        while i < n:
            c = t[i]
            if c.isspace():
                i += 1
                continue
            if c == "/":
                end = self.comment(i)
                if end:
                    i = end
                    continue
                if self.value_expected(last) and last != "<":
                    end = self.regex(i)
                    if end:
                        i, last = end, '"'
                        continue
            elif c in "\"'":
                i, last = self.string(i), '"'
                continue
            elif c == "`":
                i, last = self.template(i, parent, sink), '"'
                continue
            elif c == "<" and self.jsx and self.value_expected(last):
                end = self.jsx_element(i, parent, sink)
                if end:
                    i, last = end, ")"
                    continue
            elif c == "{":
                depth += 1
            elif c == "}":
                if depth == 0 and stop:
                    return i
                depth -= 1
            else:
                word = JS_WORD.match(t, i)
                if word:
                    i, last = word.end(), word.group()
                    continue
            last = c
            i += 1
        return n

    @staticmethod
    def value_expected(last):
        """Can a value (JSX or a regex) start after this token?

        This separates <div> from a generic such as Array<string>.
        """
        if not last or last in KEYWORDS:
            return True
        return not JS_WORD.match(last) and last not in ")]\""

    def comment(self, i):
        if self.t.startswith("//", i):
            end = self.t.find("\n", i)
        elif self.t.startswith("/*", i):
            end = self.t.find("*/", i + 2)
            end = end + 2 if end >= 0 else -1
        else:
            return None
        end = self.n if end < 0 else end
        self.comments.append((i, end))
        return end

    def string(self, i):
        quote, i = self.t[i], i + 1
        while i < self.n and self.t[i] not in (quote, "\n"):
            i += 2 if self.t[i] == "\\" else 1
        return min(i + 1, self.n)

    def regex(self, i):
        i, in_class = i + 1, False
        while i < self.n and self.t[i] != "\n":
            c = self.t[i]
            if c == "\\":
                i += 1
            elif c == "[":
                in_class = True
            elif c == "]":
                in_class = False
            elif c == "/" and not in_class:
                return i + 1
            i += 1
        return None

    def template(self, i, parent, sink):
        is_css = CSS_TEMPLATE_TAG.search(self.t, max(0, i - 160), i)
        start = i = i + 1
        while i < self.n and self.t[i] != "`":
            if self.t[i] == "\\":
                i += 2
            elif self.t.startswith("${", i):
                i = self.code(i + 2, parent, sink, True) + 1
            else:
                i += 1
        if is_css:
            self.css.append((start, min(i, self.n), True))
        return min(i + 1, self.n)

    # ---- JSX -------------------------------------------------------------

    def jsx_element(self, i, parent, sink):
        """Parse an element at '<'. Return its end, or None if it is not JSX."""
        t = self.t
        match = JSX_NAME.match(t, i + 1)
        if match:
            name, j = match.group(), match.end()
            # TypeScript generics: <T,>  <T extends U>  <T = any>
            if re.compile(r"\s*[,=]|\s+extends\s").match(t, j):
                return None
            if t.startswith("<", j):         # <Select<Option> ...>
                j = self.type_args(j)
        elif t.startswith("<>", i):
            name, j = "", i + 1
        else:
            return None

        mark = len(self.elements)
        el = Element(name, i, parent)
        self.elements.append(el)
        result = self.attributes(el, j)
        if result is None:
            del self.elements[mark:]
            return None
        el.end, closed = result
        j = el.end
        if not closed:
            if not re.compile(r"</\s*" + re.escape(name) + r"\s*>").search(t, j):
                del self.elements[mark:]     # a type cast or generic, not a tag
                return None
            j = self.jsx_children(el, j)
        sink.append(el)
        return j

    def type_args(self, i):
        depth = 0
        for j in range(i, self.n):
            if self.t[j] == "<":
                depth += 1
            elif self.t[j] == ">" and self.t[j - 1] != "=":
                depth -= 1
                if depth == 0:
                    return j + 1
        return i

    def jsx_children(self, el, i):
        t, n = self.t, self.n
        while i < n:
            if t.startswith("</", i):
                match = JSX_CLOSE.match(t, i)
                if not match:
                    i += 2
                    continue
                if match.group(1) == el.name:
                    return match.end()
                if any(a.name == match.group(1) for a in el.ancestors()):
                    return i
                i = match.end()
            elif t[i] == "<":
                end = self.jsx_element(i, el, el.children)
                i = end or i + 1
            elif t[i] == "{":
                expr = Expr()
                end = self.code(i + 1, el, expr.nodes, True)
                expr.raw = t[i + 1:end]
                el.children.append(expr)
                if el.tag == "style" and expr.raw.strip().startswith("`"):
                    self.css.append((t.index("`", i) + 1, i + 1 + len(expr.raw.rstrip()) - 1, True))
                i = end + 1
            else:
                end = i
                while end < n and t[end] not in "<{":
                    end += 1
                el.children.append(t[i:end])
                i = end
        return n

    # ---- Attributes (all dialects) ----------------------------------------

    def attributes(self, el, i):
        """Parse attributes up to '>'. Return (end, self_closing) or None."""
        t, n = self.t, self.n
        braces = self.jsx or self.kind == "svelte"
        while i < n:
            c = t[i]
            if c.isspace():
                i += 1
                continue
            if c == ">":
                return i + 1, False
            if t.startswith("/>", i):
                return i + 2, True
            if c == "/":
                i = (self.jsx and self.comment(i)) or i + 1
                continue
            if c == "{" and braces:
                end = self.code(i + 1, el, el.in_attrs, True)
                raw = re.sub(r"/\*.*?\*/", "", t[i + 1:end], flags=re.S).strip()
                if raw.startswith("..."):
                    el.spread = True
                elif raw.isidentifier():     # Svelte shorthand: {alt}
                    self.add_attr(el, raw, raw, True)
                i = end + 1
                continue
            match = (JSX_NAME if self.jsx else HTML_ATTR).match(t, i)
            if not match:
                if self.jsx:
                    return None
                i += 1
                continue
            name, i = match.group(), match.end()
            k = i
            while k < n and t[k].isspace():
                k += 1
            if k >= n or t[k] != "=":
                self.add_attr(el, name, None, False)
                continue
            i = k + 1
            while i < n and t[i].isspace():
                i += 1
            if i >= n:
                break
            if t[i] in "\"'":
                end = self.quoted(i)
                self.add_attr(el, name, t[i + 1:end], False)
                i = end + 1
            elif t[i] == "{" and braces:
                end = self.code(i + 1, el, el.in_attrs, True)
                self.add_attr(el, name, t[i + 1:end], True)
                i = end + 1
            elif self.jsx:
                end = self.jsx_element(i, el, el.in_attrs) if t[i] == "<" else None
                if not end:
                    return None
                self.add_attr(el, name, t[i:end], True)
                i = end
            else:
                end = i
                while end < n and not t[end].isspace() and t[end] != ">":
                    end += 1
                self.add_attr(el, name, t[i:end], False)
                i = end
        return None

    def quoted(self, i):
        """Index of the closing quote of an attribute value."""
        quote, i = self.t[i], i + 1
        while i < self.n and self.t[i] != quote:
            if self.kind == "svelte" and self.t[i] == "{":
                i = self.code(i + 1, None, [], True)
            i += 1
        return min(i, self.n)

    def add_attr(self, el, raw_name, raw, is_expr):
        """Normalize JSX, Vue, Svelte and Angular/Alpine names, then store."""
        name, bound = raw_name, is_expr
        if not self.jsx:
            if name in ("v-bind", "v-on"):
                el.spread = True
                return
            match = re.match(r"(?:v-bind:|x-bind:|:)(.+)", name)
            if match:
                name, bound = match.group(1).split(".")[0], True
            elif re.match(r"(?:v-on:|x-on:|on:|@)(.+)", name):
                event = re.sub(r"^(?:v-on:|x-on:|on:|@)", "", name)
                name = "on" + re.split(r"[.|]", event)[0]
            elif re.fullmatch(r"\([\w.\-]+\)", name):
                name = "on" + name[1:-1].split(".")[0]
            elif re.fullmatch(r"\[[\w.\-]+\]", name):
                name, bound = re.sub(r"^attr\.", "", name[1:-1]), True
            elif name.startswith("bind:"):
                name, bound = name[5:], True
            if name.startswith("["):         # :[dynamicName]="value"
                el.spread = True
                return
        name = name.lower()
        if name == "htmlfor":
            name = "for"

        if raw is None:                      # bare attribute
            value = None if bound else ("true" if self.jsx else "")
        elif bound:
            value = literal(raw)
            if value is ABSENT:
                return
            value = None if value is DYNAMIC else value
        elif self.kind == "svelte" and "{" in raw:
            inner = re.fullmatch(r"\{([^{}]*)\}", raw.strip())
            value = literal(inner.group(1)) if inner else DYNAMIC
            value = None if value in (DYNAMIC, ABSENT) else value
        elif self.kind == "html" and re.search(r"\{\{|<[%?]", raw):
            value = None                     # server or Angular template
        else:
            value = html.unescape(raw)
        el.attrs.setdefault(name, Attr(name, raw_name, value, raw or ""))

    # ---- HTML, Vue, Svelte -------------------------------------------------

    def markup(self):
        t, n, i = self.t, self.n, 0
        stack, top = [], []

        def add(node):
            (stack[-1].children if stack else top).append(node)

        while i < n:
            if t.startswith("<!--", i):
                end = t.find("-->", i + 4)
                i = n if end < 0 else end + 3
            elif t.startswith("<!", i):
                end = t.find(">", i)
                i = n if end < 0 else end + 1
            elif t.startswith("</", i):
                match = re.compile(r"</\s*([^\s>]*)[^>]*>").match(t, i)
                if not match:
                    i += 2
                    continue
                name = match.group(1).lower()
                for depth in range(len(stack) - 1, -1, -1):
                    if stack[depth].name.lower() == name:
                        del stack[depth:]
                        break
                i = match.end()
            elif t[i] == "<" and HTML_NAME.match(t, i + 1):
                i = self.markup_tag(i, stack, add)
            elif t.startswith("{{", i) and self.kind != "svelte":
                end = t.find("}}", i)
                end = n if end < 0 else end
                add(Expr(t[i + 2:end]))
                i = end + 2
            elif t[i] == "{" and self.kind == "svelte":
                # Skip the "/" of {/if}, or it would look like a regex.
                skip = 2 if t.startswith("{/", i) and not t.startswith("{/*", i) else 1
                end = self.code(i + skip, None, [], True)
                raw = t[i + 1:end].strip()
                add(Expr(raw, silent=bool(re.match(r"[#:/]|@const|@debug", raw))))
                i = end + 1
            else:
                end = i + 1
                while end < n and t[end] not in "<{":
                    end += 1
                add(t[i:end])
                i = end

    def markup_tag(self, i, stack, add):
        t = self.t
        match = HTML_NAME.match(t, i + 1)
        el = Element(match.group(), i, None, lowercase=self.kind == "html")
        if stack and el.tag in AUTO_CLOSE and stack[-1].tag == el.tag:
            stack.pop()
        el.parent = stack[-1] if stack else None
        self.elements.append(el)
        add(el)
        result = self.attributes(el, match.end())
        if result is None:
            el.end = self.n
            return self.n
        el.end, closed = result
        if closed or el.tag in VOID_TAGS:
            return el.end
        if el.tag in RAW_TEXT_TAGS:
            close = re.compile(r"</\s*" + el.tag, re.I).search(t, el.end)
            end = close.start() if close else self.n
            if el.tag == "style":
                lang = el.get("lang") or "css"
                if lang != "sass" and lang != "stylus":
                    self.css.append((el.end, end, lang != "css"))
            elif el.tag != "script":
                el.children.append(t[el.end:end])
            stack.append(el)                 # popped by its closing tag
            return end
        stack.append(el)
        return el.end


# --------------------------------------------------------------------------
# Accessible names
# --------------------------------------------------------------------------

def is_hidden(el):
    return el.get("aria-hidden") == "true" or (el.has("hidden") and el.get("hidden") != "false")


def is_image(el):
    return el.tag == "img" or el.name == "Image"


def content_name(el):
    """Return (text, unknown) for an element's content.

    unknown is True when part of the content is only known at runtime.
    """
    if any(el.has(a) for a in CONTENT_ATTRS):
        return "", True
    return nodes_name(el.children)


def nodes_name(nodes):
    parts, unknown = [], False
    for node in nodes:
        if isinstance(node, str):
            parts.append(html.unescape(node))
            continue
        if isinstance(node, Expr):
            raw = re.sub(r"/\*.*?\*/|^\s*//[^\n]*$", "", node.raw, flags=re.S | re.M).strip()
            if node.silent or not raw:
                continue
            value = literal(raw)
            if value is DYNAMIC:
                unknown = True
            elif value is not ABSENT and value not in ("true", "false"):
                parts.append(value)
            continue
        text, maybe = element_name(node)
        parts.append(text)
        unknown = unknown or maybe
    return " ".join(p for p in parts if p), unknown


def element_name(el):
    """The text that a child element adds to its parent's name."""
    if is_hidden(el):
        return "", False
    hidden = el.attrs.get("aria-hidden")
    if (hidden and hidden.value is None) or el.filled("aria-labelledby"):
        return "", True
    if el.filled("aria-label"):
        label = el.get("aria-label")
        return label or "", label is None
    if is_image(el):
        alt = el.attrs.get("alt")
        if alt:
            return alt.value or "", alt.value is None
        return "", el.spread
    if el.name == "" or el.name.split(".")[-1] == "Fragment":
        return nodes_name(el.children)
    if el.tag is None or el.tag in ("slot", "component"):
        return "", True                      # a component: do not guess
    if el.tag in ("script", "style", "select", "textarea", "input", "datalist"):
        return "", False
    text, unknown = content_name(el)
    return text, unknown or (el.spread and not text.strip())


def normalized(text):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text)).strip().lower()


def has_name_attr(el):
    return any(el.filled(a) for a in ("aria-label", "aria-labelledby", "title"))


# --------------------------------------------------------------------------
# Element rules
# --------------------------------------------------------------------------

def is_focusable(el):
    tabindex = el.attrs.get("tabindex")
    if tabindex:
        # An unknown or negative value is not reported as focusable.
        return bool(tabindex.value) and re.fullmatch(r"\d+", tabindex.value.strip()) is not None
    if el.has("disabled") or el.tag is None:
        return False
    if el.tag in ("a", "area"):
        return el.has("href")
    if el.tag == "input":
        return el.get("type") != "hidden"
    if el.tag in ("audio", "video"):
        return el.has("controls")
    return el.tag in ("button", "select", "textarea", "iframe", "summary")


def only_stops_propagation(attr):
    raw = attr.raw.strip()
    if not raw:
        return bool(re.search(r"[.|](stop|stopPropagation)\b", attr.raw_name))
    return bool(re.fullmatch(
        r"(?:\(?\s*\w+\s*(?::[^)]*)?\)?\s*=>\s*)?\{?\s*[\w$]+\.stopPropagation\(\)\s*;?\s*\}?", raw))


def personal_data_kind(el):
    """Which kind of personal data a field asks for, or None."""
    kind = {"email": "email", "tel": "phone"}.get(el.get("type") or "")
    if kind:
        return kind
    for attr in ("name", "id"):
        words = [w.lower() for w in re.findall(
            r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", el.get(attr) or "")]
        joined, found = " ".join(words), set(words)
        if found & {"email", "mail"}:
            return "email"
        if found & {"phone", "telephone", "mobile", "tel"}:
            return "phone"
        if found & {"pincode", "zip", "zipcode", "postcode", "postal"} or "pin code" in joined:
            return "pincode"
        if found & {"address", "street"} and not found & {"ip", "mac", "web", "url", "wallet"}:
            return "address"
        if joined == "name" or found & {"firstname", "lastname", "fullname", "surname", "username"} \
                or re.search(r"\b(first|last|full|given|family|middle|your|user) name\b", joined):
            return "name"
    return None


class Audit:
    def __init__(self, path, text):
        self.path = path
        self.text = text
        self.findings = []
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", text)]

    def line(self, pos):
        return bisect.bisect_right(self.line_starts, pos)

    def add(self, rule, pos, snippet, detail):
        severity, wcag, title, fix = RULES[rule]
        snippet = re.sub(r"\s+", " ", snippet).strip()
        if len(snippet) > 160:
            snippet = snippet[:157] + "..."
        self.findings.append({
            "rule": rule, "severity": severity, "wcag": wcag, "title": title,
            "file": self.path, "line": self.line(pos), "snippet": snippet,
            "detail": detail, "fix": fix})

    def flag(self, rule, el, detail):
        self.add(rule, el.start, self.text[el.start:el.end], detail)

    # ---- entry point -----------------------------------------------------

    def run(self):
        ext = os.path.splitext(self.path)[1].lower()
        if ext in (".css", ".scss"):
            self.check_css(0, len(self.text), ext == ".scss")
            return self.findings
        kind = {".vue": "vue", ".svelte": "svelte", ".html": "html",
                ".htm": "html", ".ts": "ts"}.get(ext, "jsx")
        doc = Parser(self.text, kind).parse()
        self.kind = kind
        self.label_targets = {
            (a.value, a.raw.strip() if a.value is None else None)
            for a in (el.attrs.get("for") for el in doc.elements) if a}

        for el in doc.elements:
            self.check_images(el)
            self.check_names(el)
            self.check_mouse_only(el)
            self.check_fields(el)
            self.check_focus(el)
            self.check_aria(el)
            self.check_embeds(el)
            if kind != "jsx":
                self.check_inline_style(el)
        self.check_headings(doc.elements)
        if kind == "html":
            self.check_title(doc.elements)
        for start, end, line_comments in doc.css:
            self.check_css(start, end, line_comments)
        if kind in ("jsx", "ts"):
            self.check_style_objects(doc)
        return self.findings

    # ---- rules -----------------------------------------------------------

    def check_images(self, el):
        if not is_image(el):
            return
        alt = el.attrs.get("alt")
        if alt is None:
            named = el.filled("aria-label") or el.filled("aria-labelledby")
            role = el.attrs.get("role")
            decorative = role and (role.value is None or role.value in ("presentation", "none"))
            if not (named or decorative or is_hidden(el) or el.spread):
                self.flag("A11Y001", el, "Screen readers may read the file name, or skip the image.")
        elif alt.value:
            text = alt.value.strip()
            if re.search(r"\.(png|jpe?g|gif|svg|webp|avif|bmp|ico|tiff?)$", text, re.I) \
                    or re.fullmatch(r"(img|dsc|image|screenshot)[_-]?\d+", text, re.I):
                self.flag("A11Y018", el, f'The alt text "{text}" looks like a file name.')
            elif re.match(r"(an?\s+|the\s+)?(image|picture) of\b", text, re.I):
                self.flag("A11Y018", el, "Screen readers already announce that this is an image.")

    def check_names(self, el):
        is_button = el.tag == "button" or (
            el.tag not in (None, "input") and el.get("role") == "button")
        is_link = (el.tag == "a" and (el.has("href") or el.get("role") == "link")
                   and not is_button) or el.name in LINK_COMPONENTS
        if not (is_button or is_link) or is_hidden(el):
            return
        text, unknown = content_name(el)
        if not text.strip() and not unknown and not el.spread and not has_name_attr(el):
            if is_button:
                self.flag("A11Y002", el, 'Screen readers announce only "button".')
            else:
                self.flag("A11Y012", el, "Screen readers announce only the URL, or nothing useful.")
        if is_link and not unknown and not el.filled("aria-labelledby"):
            if el.tag is None and any(d.tag == "a" for d in el.descendants()):
                return                       # <Link><a>..</a></Link>: the <a> is checked
            label = el.attrs.get("aria-label")
            if label and label.value is None:
                return
            name = normalized(label.value if el.filled("aria-label") else text)
            if name in VAGUE_LINK_TEXT:
                self.flag("A11Y017", el, f'"{name}" makes no sense in a list of links.')

    def check_mouse_only(self, el):
        click = el.attrs.get("onclick")
        role = el.attrs.get("role")
        keyed = any(el.has(k) for k in ("onkeydown", "onkeyup", "onkeypress"))

        if el.tag == "a":
            href = el.attrs.get("href")
            target = (href.value or "").strip().lower() if href else ""
            if target.startswith("javascript:"):
                self.flag("A11Y003", el, "The href runs a script instead of opening a page.")
            elif click and not href and not el.spread:
                if not (role and el.has("tabindex") and keyed):
                    self.flag("A11Y003", el, "Without an href, the keyboard cannot reach this link.")
            elif click and target == "#":
                self.flag("A11Y003", el, 'href="#" with a click handler is an action, not a link.')
            return

        if el.tag not in NON_INTERACTIVE_TAGS or not click or el.spread:
            return
        if only_stops_propagation(click) or is_hidden(el):
            return
        if not role or (role.value is not None and role.value not in INTERACTIVE_ROLES):
            extra = f' (role="{role.value}" is not interactive)' if role else ""
            self.flag("A11Y004", el, f"<{el.tag}> has a click handler but no interactive role{extra}.")
            return
        missing = []
        if not el.has("tabindex"):
            missing.append("tabIndex")
        if not keyed:
            missing.append("a key handler")
        if missing:
            self.flag("A11Y004", el, f"The element has a role but is missing {' and '.join(missing)}.")

    def check_fields(self, el):
        if el.tag not in ("input", "select", "textarea"):
            return
        kind = (el.get("type") or "text").lower() if el.tag == "input" else el.tag
        if kind in ("hidden", "submit", "button", "reset"):
            return

        if not el.spread and not is_hidden(el) and not self.is_labelled(el, kind):
            detail = "Nothing tells the user what to enter."
            own_id = el.attrs.get("id")
            if el.has("placeholder"):
                detail = "There is only a placeholder. It disappears when the user types, and it is not a label."
            elif el.filled("title"):
                detail = "There is only a title. Touch and keyboard users never see it."
            elif own_id and own_id.value is None:
                detail = "No label in this file uses this id. Check whether another component adds it."
            self.flag("A11Y005", el, detail)

        if kind in ("checkbox", "radio", "file", "image", "range", "color", "search"):
            return
        if not el.has("autocomplete") and not el.spread:
            data = personal_data_kind(el)
            if data:
                self.flag("A11Y019", el, f"This looks like a field for: {data}.")

    def is_labelled(self, el, kind):
        if el.filled("aria-label") or el.filled("aria-labelledby"):
            return True
        if kind == "image" and el.filled("alt"):
            return True
        own_id = el.attrs.get("id")
        if own_id and (own_id.value, own_id.raw.strip() if own_id.value is None else None) \
                in self.label_targets:
            return True
        for parent in el.ancestors():
            if parent.tag == "label":
                text, unknown = content_name(parent)
                return bool(text.strip()) or unknown or parent.filled("aria-label")
            if parent.tag is None and re.search(
                    r"label|field$|formcontrol|formitem|form-item", parent.name, re.I):
                return True                  # a wrapper that normally adds the label
        return False

    def check_focus(self, el):
        tabindex = (el.get("tabindex") or "").strip()
        if re.fullmatch(r"\d+", tabindex) and int(tabindex) > 0:
            self.flag("A11Y006", el, f"tabIndex {tabindex} jumps ahead of the natural tab order.")

        if el.has("autofocus") and el.get("autofocus") != "false":
            in_dialog = any(p.tag == "dialog" or p.get("role") in ("dialog", "alertdialog")
                            for p in el.ancestors())
            # autoFocus={props.autoFocus} only passes on the caller's choice.
            passed_on = re.match(r"(\w+\.)*autoFocus\b", el.attrs["autofocus"].raw.strip())
            # Initial focus in a dialog is correct.
            if not in_dialog and not passed_on:
                self.flag("A11Y007", el, "Screen reader users land here and miss what comes before it.")

        if el.get("aria-hidden") == "true" and not el.has("inert"):
            if is_focusable(el):
                self.flag("A11Y010", el, "The keyboard can reach it, but screen readers announce nothing.")
            else:
                inner = next((d for d in el.descendants() if is_focusable(d)), None)
                if inner:
                    self.flag("A11Y010", el, f"It contains a focusable <{inner.name}> on line "
                                             f"{self.line(inner.start)}.")

    def check_aria(self, el):
        for attr in el.attrs.values():
            name = attr.name
            camel = self.kind == "jsx" and el.tag and re.match(r"aria[A-Z]", attr.raw_name)
            if camel:
                fixed = "aria-" + name[4:]
                hint = f" Use {fixed}." if fixed in ARIA_ATTRS else ""
                self.flag("A11Y015", el, f"{attr.raw_name} is not an HTML attribute.{hint}")
            elif name.startswith("aria-") and name not in ARIA_ATTRS:
                self.flag("A11Y015", el, self.aria_problem(name, ARIA_ATTRS, "attribute"))
        # On a component, role can be an unrelated prop, e.g. <Message role="user">.
        for role in (el.get("role") or "").lower().split() if el.tag else ():
            if role not in ARIA_ROLES and not role.startswith(("doc-", "graphics-")):
                self.flag("A11Y015", el, self.aria_problem(role, ARIA_ROLES, "role"))

    @staticmethod
    def aria_problem(name, valid, what):
        if name in ARIA_13:
            return f'"{name}" is an ARIA 1.3 draft {what}, not part of ARIA 1.2. Check support first.'
        if what == "role" and name in ABSTRACT_ROLES:
            return f'"{name}" is an abstract role and must not be used in markup.'
        close = difflib.get_close_matches(name, sorted(valid), 1, 0.7)
        return f'"{name}" is not a valid ARIA {what}.' + (f' Did you mean "{close[0]}"?' if close else "")

    def check_embeds(self, el):
        if el.tag == "html" and not el.filled("lang") and not el.spread:
            self.flag("A11Y008", el, "Screen readers may read the page with the wrong pronunciation.")

        elif el.tag == "iframe":
            if not (has_name_attr(el) or is_hidden(el) or el.spread):
                self.flag("A11Y011", el, "Screen reader users cannot tell what the frame contains.")

        elif el.tag == "video":
            muted = el.has("muted") and el.get("muted") not in (None, "false")
            tracks = [d for d in el.descendants() if d.tag == "track" and
                      d.get("kind") not in ("metadata", "chapters", "descriptions")]
            _, unknown = nodes_name(el.children)
            if not (tracks or muted or unknown or is_hidden(el) or el.spread):
                self.flag("A11Y014", el, "Deaf and hard-of-hearing users miss the audio.")

        elif el.tag == "meta" and (el.get("name") or "").lower() == "viewport":
            content = (el.get("content") or "").lower()
            no_zoom = re.search(r"user-scalable\s*=\s*(no|0)\b", content)
            maximum = re.search(r"maximum-scale\s*=\s*(\d*\.?\d+)", content)
            if no_zoom:
                self.flag("A11Y016", el, "user-scalable=no stops people from zooming in.")
            elif maximum and float(maximum.group(1)) < 2:
                self.flag("A11Y016", el, f"maximum-scale={maximum.group(1)} blocks zoom to 200%.")

    def check_headings(self, elements):
        last, last_root = None, None
        for el in elements:
            match = re.fullmatch(r"h([1-6])", el.tag or "")
            level = int(match.group(1)) if match else None
            if el.get("role") == "heading" and (el.get("aria-level") or "").isdigit():
                level = int(el.get("aria-level"))
            if level is None:
                continue
            # Each JSX tree is a separate component, so start again.
            root = None
            if self.kind == "jsx":
                root = el
                for root in el.ancestors():
                    pass
            if root is last_root and last is not None and level > last + 1:
                self.flag("A11Y009", el, f"The level jumps from h{last} to h{level}.")
            last, last_root = level, root

    def check_title(self, elements):
        page = next((e for e in elements if e.tag == "html"), None)
        head = next((e for e in elements if e.tag == "head"), None)
        if not (page or head):
            return                           # a fragment or a component template
        title = next((e for e in elements if e.tag == "title"
                      and not any(p.tag == "svg" for p in e.ancestors())), None)
        if title:
            if not "".join(c for c in title.children if isinstance(c, str)).strip():
                self.flag("A11Y020", title, "The <title> is empty.")
        elif not re.search(r"%[\w.]+%|\{[{%]|<[%?]", self.text):    # not a server template
            self.flag("A11Y020", head or page, "There is no <title> element.")

    # ---- A11Y013: focus outline --------------------------------------------

    def check_inline_style(self, el):
        style = el.attrs.get("style")
        if not style or (el.get("tabindex") or "").strip() == "-1":
            return
        if style.value is not None:
            decls = [d.split(":", 1) for d in style.value.split(";") if ":" in d]
            decls = [(p.strip().lower(), v.strip(), 0) for p, v in decls]
            if find_removed_outline(decls) and not has_replacement(decls):
                self.flag("A11Y013", el, "An inline style removes the focus outline.")
        elif STYLE_OBJECT.search(style.raw) and not STYLE_OBJECT_REPLACED.search(style.raw):
            self.flag("A11Y013", el, "An inline style removes the focus outline.")

    def check_style_objects(self, doc):
        """outline: 'none' in JS objects, including style={{ ... }}."""
        source = blank(self.text, doc.comments + [(s, e) for s, e, _ in doc.css])
        for match in STYLE_OBJECT.finditer(source):
            start = open_brace(source, match.start())
            if start is None:
                continue
            block = source[start:close_brace(source, start)]
            key = source[max(0, start - 60):start].split("\n")[-1]
            if STYLE_OBJECT_REPLACED.search(block) or re.search(r"focus-visible|focusVisible", key):
                continue
            owner = next((e for e in reversed(doc.elements) if e.start < match.start() < e.end), None)
            if owner:
                if (owner.get("tabindex") or "").strip() == "-1":
                    continue
                self.flag("A11Y013", owner, "An inline style removes the focus outline.")
            else:
                line = self.line(match.start())
                self.add("A11Y013", match.start(), self.text.split("\n")[line - 1],
                         "A style object removes the focus outline.")

    def check_css(self, start, end, line_comments):
        for block in css_blocks(self.text[start:end], line_comments):
            removed = find_removed_outline(block.decls)
            if removed is None or block.exempt() or block.replaced():
                continue
            prop, value, pos = removed
            parents = [b.selector for b in block.chain() if b.selector]
            selector = parents[0] if parents else "(component root)"
            if selector.startswith(("@", "&")):
                selector = " ".join(reversed(parents))
            detail = "Keyboard users cannot see where the focus is."
            self.add("A11Y013", start + pos, f"{selector} {{ {prop}: {value} }}", detail)


# --------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------

STYLE_OBJECT = re.compile(
    r"\boutline(?:Style|Width)?['\"]?\s*:\s*(?:(['\"`])(?:none|0(?:px)?)\1|0(?![\w.]))(?!\s*\|(?!\|))")
STYLE_OBJECT_REPLACED = re.compile(
    r"\bboxShadow['\"]?\s*:(?!\s*['\"`]none)|\boutline['\"]?\s*:\s*['\"`](?!none|0)|:focus")


def blank(text, spans):
    """Replace spans with spaces, keeping line breaks and offsets."""
    chars = list(text)
    for start, end in spans:
        for i in range(start, min(end, len(chars))):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def open_brace(text, i):
    depth = 0
    while i > 0:
        i -= 1
        if text[i] == "}":
            depth += 1
        elif text[i] == "{":
            if depth == 0:
                return i
            depth -= 1
    return None


def close_brace(text, i):
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return j + 1
    return len(text)


def is_zero_or_none(value):
    value = re.sub(r"\s*!important$", "", value.strip().lower())
    return re.fullmatch(r"none|0(px|em|rem)?|(0(px)?\s+none|none\s+0(px)?)(\s+\S+)?", value) is not None


def find_removed_outline(decls):
    """The declaration that removes the outline, if the last one to apply does."""
    removed = None
    for prop, value, pos in decls:
        if prop in ("outline", "outline-style", "outline-width"):
            removed = (prop, value, pos) if is_zero_or_none(value) else None
    return removed


def has_replacement(decls):
    for prop, value, _ in decls:
        if prop == "@apply":
            if re.search(r"\b(ring|shadow|border|outline)-(?!none)", value):
                return True
        elif re.match(r"(box-shadow|border|background|text-decoration)", prop):
            if not is_zero_or_none(value) and value.strip().lower() not in ("transparent", "inherit"):
                return True
    return False


def split_selectors(selector):
    parts, depth, current = [], 0, ""
    for c in selector:
        depth += (c in "([") - (c in ")]")
        if c == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += c
    return [p for p in parts + [current] if p.strip()]


class Block:
    def __init__(self, selector, parent):
        self.selector = re.sub(r"\s+", " ", selector).strip()
        self.parent = parent
        self.decls = []
        self.nested = []
        if parent:
            parent.nested.append(self)

    def chain(self):
        node = self
        while node:
            yield node
            node = node.parent

    def every_selector(self, pattern):
        return any(parts and all(re.search(pattern, p) for p in parts)
                   for parts in (split_selectors(b.selector) for b in self.chain()))

    def exempt(self):
        return self.every_selector(r":focus-visible") \
            or self.every_selector(r"\[tabindex=[\"']?-1[\"']?\]")

    def replaced(self):
        # A border or shadow only marks focus if it is set in a :focus rule.
        if any(":focus" in b.selector for b in self.chain()) and has_replacement(self.decls):
            return True
        return any(":focus" in b.selector and (
            has_replacement(b.decls) or any(
                p == "outline" and not is_zero_or_none(v) for p, v, _ in b.decls))
            for b in self.nested)


def css_blocks(text, line_comments):
    """Parse CSS or SCSS into Blocks. The first one holds root declarations."""
    pattern = r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|url\([^)\"']*\)|/\*.*?(?:\*/|\Z)"
    if line_comments:
        pattern += r"|//[^\n]*"
    spans = [m.span() for m in re.finditer(pattern, text, re.S) if m.group().startswith("/")]
    text = blank(text, spans)

    root = current = Block("", None)
    blocks, start, i, parens = [root], 0, 0, 0

    def declaration(end):
        raw = text[start:end]
        pos = start + len(raw) - len(raw.lstrip())
        raw = raw.strip()
        if raw.startswith("@apply"):
            current.decls.append(("@apply", raw[6:].strip(), pos))
        elif ":" in raw:
            prop, value = raw.split(":", 1)
            current.decls.append((prop.strip().lower(), value.strip(), pos))

    while i < len(text):
        c = text[i]
        if c in "\"'":
            end = i + 1
            while end < len(text) and text[end] not in (c, "\n"):
                end += 2 if text[end] == "\\" else 1
            i = end
        elif c in "#$" and text.startswith("{", i + 1):      # #{$x} and ${x}
            i = close_brace(text, i + 1) - 1
        elif c == "(":
            parens += 1
        elif c == ")":
            parens = max(0, parens - 1)
        elif c == "{" and not parens:
            current = Block(text[start:i], current)
            blocks.append(current)
            start = i + 1
        elif c == "}" and not parens:
            declaration(i)
            current = current.parent or root
            start = i + 1
        elif c == ";" and not parens:
            declaration(i)
            start = i + 1
        i += 1
    declaration(len(text))
    return blocks


# --------------------------------------------------------------------------
# Files and output
# --------------------------------------------------------------------------

def collect_files(paths):
    files = []
    for path in paths:
        if os.path.isfile(path):
            if os.path.splitext(path)[1].lower() in EXTENSIONS:
                files.append(path)           # named explicitly: always scan it
            else:
                print(f"warning: unsupported file type, skipped: {path}", file=sys.stderr)
            continue
        for folder, dirs, names in os.walk(path):
            # Do not report this skill's own examples when scanning a project.
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and
                             os.path.realpath(os.path.join(folder, d)) != SKILL_DIR)
            files += [os.path.join(folder, name) for name in sorted(names)
                      if os.path.splitext(name)[1].lower() in EXTENSIONS
                      and not SKIP_FILE.search(name)]
    seen, unique = set(), []
    for name in files:
        key = os.path.realpath(name)
        if key not in seen:
            seen.add(key)
            unique.append(name)
    return unique


def display_path(path):
    try:
        relative = os.path.relpath(path)
        path = path if relative.startswith("..") else relative
    except ValueError:                       # another drive on Windows
        pass
    return path.replace(os.sep, "/")


def scan(files):
    findings, failed = [], []
    for name in files:
        shown = display_path(name)
        try:
            with open(name, encoding="utf-8-sig", errors="replace") as handle:
                text = handle.read()
            findings += Audit(shown, text).run()
        except (OSError, RecursionError) as error:
            failed.append({"file": shown, "error": f"{type(error).__name__}: {error}"})
            print(f"warning: could not scan {shown}: {error}", file=sys.stderr)
    order = {"error": 0, "warning": 1}
    findings.sort(key=lambda f: (order[f["severity"]], f["file"], f["line"], f["rule"]))
    return findings, failed


def mark_tags(text):
    """Put tags in code spans, so that Markdown viewers do not hide them."""
    return re.sub(r"<[^<>]+>", lambda m: f"`{m.group()}`", text)


def code_span(text):
    return f"`` {text} ``" if "`" in text else f"`{text}`"


def to_markdown(findings, failed, file_count):
    severities = Counter(f["severity"] for f in findings)
    lines = ["# Static accessibility scan", "",
             f"Files scanned: {file_count} | Errors: {severities['error']} | "
             f"Warnings: {severities['warning']}", ""]
    if failed:
        lines += ["Files that could not be scanned:", ""]
        lines += [f"- {f['file']}: {f['error']}" for f in failed] + [""]
    if not findings:
        return "\n".join(lines + [
            "No issues found by the static rules. This does not prove that the code is accessible: "
            "continue with the manual checks."])
    lines += ["## Summary by rule", "", "| Rule | Severity | WCAG | Issue | Count |",
              "| --- | --- | --- | --- | --- |"]
    for rule, count in sorted(Counter(f["rule"] for f in findings).items()):
        severity, wcag, title, _ = RULES[rule]
        lines.append(f"| {rule} | {severity} | {wcag} | {mark_tags(title)} | {count} |")
    lines += ["", "## Findings", ""]
    for f in findings:
        lines += [f"### {f['severity'].upper()} {f['rule']} (WCAG {f['wcag']}): {f['title']}", "",
                  f"- Where: {f['file']}:{f['line']}",
                  f"- Code: {code_span(f['snippet'])}",
                  f"- Detail: {mark_tags(f['detail'])}",
                  f"- Fix: {mark_tags(f['fix'])}", ""]
    lines.append("These are leads to confirm. Check each one in the source before you report it.")
    return "\n".join(lines)


def to_json(findings, failed, file_count):
    severities = Counter(f["severity"] for f in findings)
    return json.dumps({
        "summary": {"files": file_count, "errors": severities["error"],
                    "warnings": severities["warning"],
                    "by_rule": dict(sorted(Counter(f["rule"] for f in findings).items()))},
        "failed": failed,
        "findings": findings}, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="Static WCAG 2.2 AA scan of web UI source code.")
    parser.add_argument("paths", nargs="+", help="files or folders to scan")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="output format")
    parser.add_argument("--fail-on", choices=("error", "warning"),
                        help="exit 1 if there are findings at this level or above")
    args = parser.parse_args()

    missing = [p for p in args.paths if not os.path.exists(p)]
    if missing:
        parser.error("path not found: " + ", ".join(missing))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.setrecursionlimit(10000)

    files = collect_files(args.paths)
    if not files:
        print("warning: no supported files found", file=sys.stderr)
    findings, failed = scan(files)
    render = to_json if args.format == "json" else to_markdown
    print(render(findings, failed, len(files)))

    levels = {f["severity"] for f in findings}
    if args.fail_on and ("error" in levels or (args.fail_on == "warning" and levels)):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
