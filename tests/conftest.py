"""Load the feed code without Home Assistant installed."""
import os
import sys
import types

PKG = os.path.join(os.path.dirname(__file__), "..", "custom_components", "twmetro")
pkg = types.ModuleType("twmetro")
pkg.__path__ = [PKG]
sys.modules.setdefault("twmetro", pkg)
