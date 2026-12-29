# SPDX-FileCopyrightText: The pynxtools-xas Authors
#
# This file is part of pynxtools-xas.
#
# SPDX-License-Identifier: Apache-2.0
"""Reader implementation for X-ray Absorption Spectroscopy (XAS) data."""

import logging
from collections import Counter
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import ClassVar

from pynxtools.dataconverter.readers.multi.reader import MultiFormatReader
from pynxtools.dataconverter.readers.parsers.file_parser import FileParser
from pynxtools.dataconverter.readers.parsers.parsed_data import ParsedData

from pynxtools_xas.parsers import (
    EsrfFluoParser,
    EsrfTransParser,
    MySpotParser,
    OscarsXdiParser,
    SpecsXYParser,
)
from pynxtools_xas.parsers.hdf5_utils import sanitize_entry_name

logger = logging.getLogger("pynxtools")


class XASReader(MultiFormatReader):
    """Reader for XAS."""

    # NXxas itself is a valid standalone application definition; the
    # technique-specific subclasses extend it with detection-mode semantics.
    supported_nxdls: list[str] = [
        "NXxas",
        "NXxas_tey",
        "NXxas_trans",
        "NXxas_herfd",
        "NXxas_pey",
        "NXxas_pfy",
        "NXxas_tfy",
    ]

    # pynxtools finds the parser for each data file.
    file_parsers: ClassVar[list[type[FileParser]]] = [
        EsrfFluoParser,
        EsrfTransParser,
        MySpotParser,
        OscarsXdiParser,
        SpecsXYParser,
    ]
    # The config file for the spectra of each parser. A config file of the
    # user (-c) wins over these.
    parser_configs: ClassVar[dict[type[FileParser], Traversable]] = {
        parser: files("pynxtools_xas") / "config" / parser.config_file
        for parser in file_parsers
    }

    # ELN files: "sample" becomes the group SAMPLE[sample].
    CONVERT_DICT: dict[str, str] = {"sample": "SAMPLE[sample]"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.extensions = {
            ".yml": self.handle_eln_file,
            ".yaml": self.handle_eln_file,
            ".json": self.set_config_file,
        }

    def combine_entries(self, name: str, entries: list[ParsedData]) -> ParsedData:
        """Keep scans with the same name from different files apart.

        ``post_process`` gives each of these scans its own entry name, so it
        does not matter which one is returned here.
        """
        return entries[0]

    def post_process(self) -> None:
        """Give every scan its own entry name, see ``unique_entries``."""
        self.parsed = self.unique_entries()

    def unique_entries(self) -> dict[str, ParsedData]:
        """
        Collect the spectra of all input files under unique entry names.

        An entry is named after its scan inside the file. If several files
        contain a scan with the same name, the file name (without extension) is
        prepended with "__", and then parent folder names, one level at a time,
        until the names are unique (first.h5 and second.h5 give
        first__scan_1 and second__scan_1; a/data.h5 and b/data.h5 give
        a__data__scan_1 and b__data__scan_1).
        """
        # The spectra of each file, by the full path of the file.
        spectra_by_file: dict[Path, dict[str, ParsedData]] = {}
        for parser, probe in self.parsed_files:
            path = probe.path.resolve()
            if path in spectra_by_file:
                logger.warning(f"{probe.path} was given more than once; using it once.")
                continue
            spectra_by_file[path] = parser.data

        # one item per (file, scan); its prefix parts are the folders and the stem
        items = [
            (path.parent.parts[1:] + (path.stem,), scan, spectrum)
            for path, spectra in spectra_by_file.items()
            for scan, spectrum in spectra.items()
        ]
        depth = [0] * len(items)

        def name(index: int) -> str:
            parts, scan, _ = items[index]
            if depth[index] == 0:
                return scan
            return sanitize_entry_name("__".join(parts[-depth[index] :] + (scan,)))

        while True:
            counts = Counter(name(i) for i in range(len(items)))
            clashing = [i for i in range(len(items)) if counts[name(i)] > 1]
            if not clashing:
                return {name(i): items[i][2] for i in range(len(items))}
            for i in clashing:
                if depth[i] == len(items[i][0]):
                    raise ValueError(
                        f"Could not find a unique entry name for scan '{items[i][1]}'."
                    )
                depth[i] += 1


READER = XASReader
