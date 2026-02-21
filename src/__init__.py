"""
Portuguese Verb Conjugator - Anki Add-on

Auto-generates flashcards with Portuguese verb conjugations.
"""

import os
import sys

# Add bundled dependencies to path
_vendor_dir = os.path.join(os.path.dirname(__file__), "vendor")
if os.path.isdir(_vendor_dir):
    sys.path.insert(0, _vendor_dir)
