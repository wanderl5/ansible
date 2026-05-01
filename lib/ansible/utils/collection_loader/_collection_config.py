# (c) 2019 Ansible Project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

# CAUTION: This implementation of the collection loader is used by ansible-test.
#          Because of this, it must be compatible with all Python versions supported on the controller or remote.

from __future__ import annotations

from . import _to_text


class _EventSource:
    def __init__(self):
        self._handlers = set()

    def __iadd__(self, handler):
        if not callable(handler):
            raise ValueError('handler must be callable')
        self._handlers.add(handler)
        return self

    def __isub__(self, handler):
        try:
            self._handlers.remove(handler)
        except KeyError:
            pass

        return self

    def _on_exception(self, handler, exc, *args, **kwargs):
        # if we return True, we want the caller to re-raise
        return True

    def fire(self, *args, **kwargs):
        for h in self._handlers:
            try:
                h(*args, **kwargs)
            except Exception as ex:
                if self._on_exception(h, ex, *args, **kwargs):
                    raise


class _AnsibleCollectionConfig(type):
    def __init__(cls, meta, name, bases):
        cls._collection_finder = None
        cls._default_collection = None
        cls._on_collection_load = _EventSource()

    @property
    def collection_finder(cls):
        return cls._collection_finder

    @collection_finder.setter
    def collection_finder(cls, value):
        if cls._collection_finder:
            raise ValueError('an AnsibleCollectionFinder has already been configured')

        cls._collection_finder = value

    @property
    def collection_paths(cls):
        cls._require_finder()
        return [_to_text(p) for p in cls._collection_finder._n_collection_paths]

    @collection_paths.setter
    def collection_paths(cls, value):
        """
        Set the collection paths and clear all relevant caches.
        
        This allows updating collections_paths during playbook execution,
        ensuring subsequent plugin searches will use the new paths.
        """
        cls._require_finder()
        cls._collection_finder.set_configured_paths(value)
        
        # Also clear all plugin loader caches
        from ansible.plugins.loader import get_all_plugin_loaders
        for name, loader in get_all_plugin_loaders():
            loader._clear_caches()

    def clear_caches(cls):
        """
        Clear all collection and plugin caches.

        This can be called to force a full reload of all collection and plugin discovery.
        """
        cls._require_finder()

        # Clear all plugin loader caches FIRST, before clearing finder caches.
        # This is important because some plugin loaders may access collection_paths
        # during their initialization or cache clearing, which would re-populate
        # the finder cache if we cleared it first.
        from ansible.plugins.loader import get_all_plugin_loaders
        for name, loader in get_all_plugin_loaders():
            loader._clear_caches()

        # NOW clear collection finder caches (after plugin loaders, in case they re-populated)
        cls._collection_finder._n_cached_collection_paths = None
        cls._collection_finder._n_cached_collection_qualified_paths = None

        # Clear sys.path_importer_cache
        import sys
        sys.path_importer_cache.clear()

    @property
    def _internal_collections(cls):
        cls._require_finder()
        return cls._collection_finder._internal_collections

    @property
    def default_collection(cls):
        return cls._default_collection

    @default_collection.setter
    def default_collection(cls, value):

        cls._default_collection = value

    @property
    def on_collection_load(cls):
        return cls._on_collection_load

    @on_collection_load.setter
    def on_collection_load(cls, value):
        if value is not cls._on_collection_load:
            raise ValueError('on_collection_load is not directly settable (use +=)')

    @property
    def playbook_paths(cls):
        cls._require_finder()
        return [_to_text(p) for p in cls._collection_finder._n_playbook_paths]

    @playbook_paths.setter
    def playbook_paths(cls, value):
        cls._require_finder()
        cls._collection_finder.set_playbook_paths(value)

    def _require_finder(cls):
        if not cls._collection_finder:
            raise NotImplementedError('an AnsibleCollectionFinder has not been installed in this process')


# concrete class of our metaclass type that defines the class properties we want

class AnsibleCollectionConfig(object, metaclass=_AnsibleCollectionConfig):
    pass
