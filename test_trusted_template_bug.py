#!/usr/bin/env python
"""
Test script to reproduce the bug where TrustedAsTemplate tags are lost
when variables are used in conditionals.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Add the test directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "lib"))

from ansible._internal._datatag._tags import TrustedAsTemplate
from ansible._internal._templating._engine import TemplateEngine


def test_trusted_template_after_conditional():
    """Test that TrustedAsTemplate tags are preserved after using the variable in a conditional."""
    
    # Create a trusted template string
    template_str = TrustedAsTemplate().tag("Hello {{ name }}!")
    
    # Create variables
    variables = {
        "my_template": template_str,
        "name": "World"
    }
    
    # Create templar
    templar = TemplateEngine(variables=variables)
    
    print("=== Initial state ===")
    print(f"my_template value: {variables['my_template']!r}")
    print(f"my_template is TrustedAsTemplate: {TrustedAsTemplate.is_tagged_on(variables['my_template'])}")
    print()
    
    # First, evaluate a conditional that uses the variable
    print("=== Evaluating conditional 'my_template' ===")
    cond_result = templar.evaluate_conditional("my_template")
    print(f"Conditional result: {cond_result}")
    print()
    
    print("=== After conditional evaluation ===")
    print(f"my_template value: {variables['my_template']!r}")
    print(f"my_template is TrustedAsTemplate: {TrustedAsTemplate.is_tagged_on(variables['my_template'])}")
    print()
    
    # Now try to template the variable again - this should work but fails due to the bug
    print("=== Attempting to template 'my_template' ===")
    try:
        result = templar.template(template_str)
        print(f"Template result (using original): {result}")
    except Exception as e:
        print(f"Error templating original: {e}")
    
    try:
        result = templar.template(variables['my_template'])
        print(f"Template result (using variable): {result}")
    except Exception as e:
        print(f"Error templating variable: {e}")
    
    print()
    print("=== Checking if tag was lost ===")
    if not TrustedAsTemplate.is_tagged_on(variables['my_template']):
        print("BUG CONFIRMED: TrustedAsTemplate tag was lost!")
    else:
        print("Tag was preserved correctly.")


if __name__ == "__main__":
    test_trusted_template_after_conditional()
