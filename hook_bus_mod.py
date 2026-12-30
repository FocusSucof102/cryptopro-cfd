"""Centralny Router Zdarzen (Plugin Event Bus) — izoluje wtyczki od rdzenia systemu."""
import os
import glob
import importlib.util

PLUGINS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins")
_LOADED = []

def reload_plugins():
    """Wczytuje bezpiecznie wszystkie wtyczki z katalogu plugins/*.py."""
    global _LOADED
    mods = []
    if os.path.isdir(PLUGINS_DIR):
        for path in sorted(glob.glob(os.path.join(PLUGINS_DIR, "*.py"))):
            if os.path.basename(path).startswith("_"):
                continue
            name = "plugin_" + os.path.basename(path)[:-3]
            try:
                spec = importlib.util.spec_from_file_location(name, path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                mods.append(mod)
            except Exception as err:
                print(f"PLUGIN_LOAD_ERR ({os.path.basename(path)}): {err}", flush=True)
    _LOADED = mods
    return mods

def emit(hook_name, *args, **kwargs):
    """Wywoluje wskazany hook we wszystkich wtyczkach w pelnej izolacji bledow."""
    if not _LOADED:
        reload_plugins()
    results = []
    for mod in _LOADED:
        fn = getattr(mod, hook_name, None)
        if callable(fn):
            try:
                res = fn(*args, **kwargs)
                if res is not None:
                    results.append(res)
            except Exception as err:
                print(f"PLUGIN_EXEC_ERR ({getattr(mod, '__name__', '?')}.{hook_name}): {err}", flush=True)
    return results


