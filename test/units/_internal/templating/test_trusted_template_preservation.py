from __future__ import annotations

import unittest

from ansible._internal._templating._engine import TemplateEngine
from ansible._internal._datatag._tags import TrustedAsTemplate
from ansible.plugins.loader import init_plugin_loader


class TestTrustedTemplatePreservation(unittest.TestCase):
    """Test that TrustedAsTemplate tags are preserved after conditional evaluation."""

    def setUp(self):
        init_plugin_loader()

    def test_trusted_template_preserved_after_conditional(self):
        """
        Test that a variable marked as TrustedAsTemplate retains its tag
        after being used in a conditional evaluation.

        This addresses the bug where the TrustedAsTemplate tag was lost
        when variables were accessed during conditional evaluation,
        causing subsequent template rendering to fail.
        """
        template_str = TrustedAsTemplate().tag("Hello {{ name }}!")

        variables = {
            "my_template": template_str,
            "name": "World"
        }

        templar = TemplateEngine(variables=variables)

        self.assertTrue(TrustedAsTemplate.is_tagged_on(variables["my_template"]))

        trusted_conditional = TrustedAsTemplate().tag("my_template")
        cond_result = templar.evaluate_conditional(trusted_conditional)

        self.assertTrue(cond_result)

        self.assertTrue(
            TrustedAsTemplate.is_tagged_on(variables["my_template"]),
            "TrustedAsTemplate tag should be preserved after conditional evaluation"
        )

        result = templar.template(variables["my_template"])
        self.assertEqual(result, "Hello World!")

    def test_trusted_template_in_task_context(self):
        """
        Simulate the actual task execution flow:
        1. Evaluate when condition using a trusted template variable
        2. Use the same variable in task attributes
        """
        template_str = TrustedAsTemplate().tag("{{ greeting }}")

        variables = {
            "my_var": template_str,
            "greeting": "Hello from task"
        }

        templar = TemplateEngine(variables=variables)

        trusted_conditional = TrustedAsTemplate().tag("my_var")
        templar.evaluate_conditional(trusted_conditional)

        self.assertTrue(TrustedAsTemplate.is_tagged_on(variables["my_var"]))

        result = templar.template(variables["my_var"])
        self.assertEqual(result, "Hello from task")

    def test_exploding_dict_still_works_in_conditional(self):
        """
        Test that ExplodingDict still works correctly in conditional evaluation,
        verifying that our fix doesn't break this existing test case.
        """
        class ExplodingDict(dict):
            """A dict subclass that explodes when copied or iterated via `dict()`."""
            def __iter__(self):
                raise NotImplementedError()
            def keys(self):
                raise NotImplementedError()

        template_vars = ExplodingDict()

        # This should not explode, just like in the original test case
        self.assertEqual(
            TemplateEngine(variables=template_vars).template(TrustedAsTemplate().tag("{{ 1 }}")),
            1
        )

    def test_lazy_variable_preserves_tags_after_conditional(self):
        """
        Test that variables in lazy containers preserve their TrustedAsTemplate tags
        after being accessed in conditional evaluation.
        """
        from ansible._internal._templating._lazy_containers import _AnsibleLazyTemplateMixin

        template_str = TrustedAsTemplate().tag("Hello {{ name }}!")

        variables = {
            "my_template": template_str,
            "name": "World"
        }

        templar = TemplateEngine(variables=variables)

        # Wrap variables in a lazy container
        lazy_vars = _AnsibleLazyTemplateMixin._try_create(variables.copy())

        # Create a new templar with lazy variables
        templar_lazy = TemplateEngine(variables=lazy_vars)

        # Get the original reference
        my_template_ref = lazy_vars["my_template"]
        self.assertTrue(TrustedAsTemplate.is_tagged_on(my_template_ref))

        # Evaluate conditional
        trusted_conditional = TrustedAsTemplate().tag("my_template")
        cond_result = templar_lazy.evaluate_conditional(trusted_conditional)
        self.assertTrue(cond_result)

        # Check that the reference is still the same and tag is preserved
        my_template_after = lazy_vars["my_template"]
        self.assertEqual(my_template_ref, my_template_after)
        self.assertTrue(TrustedAsTemplate.is_tagged_on(my_template_after))

        # Template should still render correctly
        result = templar_lazy.template(my_template_after)
        self.assertEqual(result, "Hello World!")


if __name__ == "__main__":
    unittest.main()
