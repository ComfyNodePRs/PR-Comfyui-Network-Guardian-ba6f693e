"""
ComfyUI Network Guardian
Protects your workflows from network interruptions
"""

from .src.comfyuinetworkguardian.filesystem_guardian import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = [
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
]

__version__ = "1.0.0"
__author__ = "pdale-boop"
