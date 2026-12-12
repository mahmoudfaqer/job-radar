"""A tiny, dependency-free HTML tree builder.

Every board we read serves plain server-rendered HTML, so a small tolerant
parser is enough: we need tags, attributes and text, nothing more. Keeping it
in the standard library means the radar runs anywhere Python 3 runs, with no
pip install step.
"""

from html.parser import HTMLParser

# Tags that never have children, so we must not push them on the stack.
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

# Content of these tags is never useful to us and can be huge.
SKIP_TAGS = {"script", "style", "noscript", "svg", "template"}


class Node:
    """One element in the tree. Text children are plain strings."""

    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag = tag
        self.attrs = dict(attrs or {})
        self.children = []
        self.parent = parent

    # -- attributes ------------------------------------------------------
    def get(self, name, default=""):
        value = self.attrs.get(name)
        return default if value is None else value

    @property
    def classes(self):
        return set(self.get("class").split())

    def has_class(self, name):
        return name in self.classes

    # -- text ------------------------------------------------------------
    def text(self):
        """All descendant text, whitespace collapsed into single spaces."""
        parts = []
        stack = [self]
        while stack:
            node = stack.pop()
            if isinstance(node, str):
                parts.append(node)
            elif node.tag not in SKIP_TAGS:
                stack.extend(reversed(node.children))
        return " ".join(" ".join(parts).split())

    # -- traversal -------------------------------------------------------
    def walk(self):
        """Yield this node and every descendant element, depth first."""
        stack = [self]
        while stack:
            node = stack.pop()
            if isinstance(node, str):
                continue
            yield node
            stack.extend(reversed([c for c in node.children if isinstance(c, Node)]))

    def find_all(self, tag=None, cls=None, pred=None):
        """Descendant elements matching tag, class and/or a predicate."""
        found = []
        for node in self.walk():
            if node is self:
                continue
            if tag and node.tag != tag:
                continue
            if cls and not node.has_class(cls):
                continue
            if pred and not pred(node):
                continue
            found.append(node)
        return found

    def find(self, tag=None, cls=None, pred=None):
        """First matching descendant, or None."""
        found = self.find_all(tag=tag, cls=cls, pred=pred)
        return found[0] if found else None

    def closest(self, pred, max_up=8):
        """Walk up the parent chain to the nearest node matching pred."""
        node = self
        for _ in range(max_up):
            node = node.parent
            if node is None:
                return None
            if pred(node):
                return node
        return None

    def __repr__(self):  # pragma: no cover - debugging aid
        cls = self.get("class")
        return "<%s%s>" % (self.tag, (' class="%s"' % cls) if cls else "")


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        # Pop back to the matching open tag. Boards serve slightly broken
        # markup; if the tag was never opened we just ignore the close.
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if data.strip():
            self.stack[-1].children.append(data)


def parse(html):
    """Parse an HTML string into a Node tree and return the document root."""
    builder = _Builder()
    builder.feed(html)
    builder.close()
    return builder.root
