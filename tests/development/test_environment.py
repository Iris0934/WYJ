"""验证 LANGUAGE.md §5 的绑定和局部、全局环境查找。"""

import unittest

from interpreter.environment import Environment
from interpreter.errors import ErrorCode, WyjError
from interpreter.source_positions import SourcePosition, SourceSpan


class EnvironmentTests(unittest.TestCase):
    """使用独立环境验证绑定规则。"""

    def setUp(self):
        start = SourcePosition(4, 1, 5)
        self.span = SourceSpan("environment.wyj", start, start)
        self.global_env = Environment()
        self.local = Environment(self.global_env)

    def test_defines_null_and_rebinds_with_dynamic_type(self):
        self.local.define("a", None)
        self.assertIsNone(self.local.lookup("a", self.span))
        self.assertIs(self.local.resolve("a", self.span), self.local)
        self.local.define("a", 7)
        self.local.define("a", "改变")
        self.assertEqual(self.local.lookup("a", self.span), "改变")

    def test_reads_global_before_local_binding_and_shadows_it(self):
        self.global_env.define("a", 7)
        self.assertEqual(self.local.lookup("a", self.span), 7)
        self.local.define("a", None)
        self.assertIsNone(self.local.lookup("a", self.span))
        self.assertEqual(self.global_env.lookup("a", self.span), 7)

    def test_resolves_existing_binding_for_update(self):
        self.global_env.define("a", None)
        target = self.local.resolve("a", self.span)
        self.assertIs(target, self.global_env)
        target.define("a", True)
        self.assertIs(self.local.lookup("a", self.span), True)

    def test_sibling_and_other_global_are_invisible(self):
        self.local.define("private", 1)
        self.global_env.define("global", 2)
        for env, name in ((Environment(self.global_env), "private"), (Environment(), "global")):
            with self.subTest(name=name):
                with self.assertRaises(WyjError) as error:
                    env.lookup(name, self.span)
                self.assertIs(error.exception.code, ErrorCode.NAME)

    def test_unknown_read_and_resolution_report_name_location(self):
        for access in (self.local.lookup, self.local.resolve):
            with self.subTest(access=access.__name__):
                with self.assertRaises(WyjError) as error:
                    access("missing", self.span)
                self.assertIs(error.exception.code, ErrorCode.NAME)
                self.assertIs(error.exception.span, self.span)

    def test_binding_retains_shared_array(self):
        array = [1]
        self.global_env.define("values", array)
        self.local.define("alias", self.local.lookup("values", self.span))
        self.assertIs(self.local.lookup("alias", self.span), array)
        self.local.define("alias", [])
        self.assertIs(self.global_env.lookup("values", self.span), array)
