# SPDX-FileCopyrightText: The pynxtools-xas Authors
#
# This file is part of pynxtools-xas.
#
# SPDX-License-Identifier: Apache-2.0
"""Base classes for the XAS parsers and the spectrum they return."""

from typing import Any, ClassVar, Literal

import numpy as np
from pynxtools.dataconverter.readers.parsers.file_parser import FileParser
from pynxtools.dataconverter.readers.parsers.parsed_data import ParsedData

VendorType = Literal["specs", "esrf", "oscars", "myspot", "various"]


class ParsedSpectrum(ParsedData):
    """
    One XAS spectrum, as a ``ParsedData`` of pynxtools.

    The arrays are kept in ``data`` under fixed names, so the config files
    can read them with ``@data:energy``, ``@data:intensity`` and
    ``@data:intensity_errors``. The metadata is read with ``@attrs:<key>``.
    """

    def __init__(
        self,
        energy: np.ndarray,
        intensity: np.ndarray,
        intensity_errors: np.ndarray | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        data = {"energy": energy, "intensity": intensity}
        # Only spectra with several scans have errors.
        if intensity_errors is not None:
            data["intensity_errors"] = intensity_errors
        super().__init__(data=data, metadata=metadata or {})

    def __repr__(self) -> str:
        size = self.data["energy"].size
        lines = [f"ParsedSpectrum with {size} points"]
        lines.append(f"  metadata ({len(self.metadata)} keys):")
        for key, value in sorted(self.metadata.items()):
            text = str(value)
            if len(text) > 60:
                text = text[:57] + "..."
            lines.append(f"    {key:<50}  {text}")
        return "\n".join(lines)


class _XASParser(FileParser):
    """
    The base class of the XAS parsers.

    pynxtools checks the file extension and calls ``matches_file`` to find
    the parser for a file. Then ``_parse`` reads the file and returns one
    ``ParsedSpectrum`` per scan, by entry name.

    Attributes:
        config_file: The name of the config file in the ``config`` folder
            that maps the spectra of this parser to NeXus.
        metadata_field_map: Short metadata names that the config files use,
            each with the key in the file where its value is.
    """

    config_file: ClassVar[str] = ""
    supported_vendor: ClassVar[VendorType | None] = None
    metadata_field_map: ClassVar[dict[str, str]] = {}

    def map_metadata_fields(self, metadata: dict[str, Any]) -> None:
        """Add the short names of ``metadata_field_map`` to ``metadata``.

        Each short name gets the value of its key in the file, or None if the
        file does not have that key.
        """
        for short_name, file_key in self.metadata_field_map.items():
            metadata[short_name] = metadata.get(file_key)
