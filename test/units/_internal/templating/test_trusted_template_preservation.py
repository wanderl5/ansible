from __future__ import annotations

import unittest

from ansible._internal._templating._engine import TemplateEngine
from ansible.module_utils._internal._datatag._tags import TrustedAsTemplate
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


if __name__ == "__main__":
    unittest.main()
