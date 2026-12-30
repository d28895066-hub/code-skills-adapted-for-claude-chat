"""Every module in this folder that defines PLATFORM is picked up automatically."""
import importlib
import pkgutil


def all_platforms():
    found = {}
    for info in pkgutil.iter_modules(__path__):
        module = importlib.import_module(f"{__name__}.{info.name}")
        platform = getattr(module, "PLATFORM", None)
        if platform:
            found[platform.id] = platform
    return dict(sorted(found.items()))
