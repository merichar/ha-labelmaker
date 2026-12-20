"""Errors raised while loading layouts and building decals."""


class LayoutError(ValueError):
    """A layout file is invalid."""


class DecalError(ValueError):
    """A decal can't be built from the given layout and icons."""
