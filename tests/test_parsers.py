# SPDX-FileCopyrightText: The pynxtools-xas Authors
#
# This file is part of pynxtools-xas.
#
# SPDX-License-Identifier: Apache-2.0
"""The XAS parsers work with the file parsers of pynxtools."""

from pathlib import Path

import h5py
import numpy as np
import pytest
from pynxtools.dataconverter.readers.parsers.probe import FileProbe
from pynxtools.dataconverter.readers.parsers.registry import (
    ParserRegistry,
    UnsupportedFileError,
)
from pynxtools.dataconverter.template import Template

from pynxtools_xas.parsers import (
    EsrfFluoParser,
    EsrfTransParser,
    MySpotParser,
    OscarsXdiParser,
    ParsedSpectrum,
    SpecsXYParser,
)
from pynxtools_xas.reader import XASReader

DATA = Path(__file__).parent / "data"


def _myspot_file(folder: Path) -> Path:
    """Write a small mySpot file: one scan with an energy axis in keV."""
    path = folder / "myspot.h5"
    with h5py.File(path, "w") as h5_file:
        scan = h5_file.create_group("9.1")
        scan.attrs["NX_class"] = "NXentry"
        scan["measurement/dcm_p_energy"] = np.array([20.0, 20.1, 20.2])
        scan["measurement/normalised_roi_5"] = np.array([1.0, 2.0, 3.0])
    return path


# Each test file, with the parser that reads it.
FILES = [
    pytest.param(
        DATA / "specs_xy_aey" / "2023-12-07_ID-39088_LaSrCoO3_BARIS_H2-500C.xy",
        SpecsXYParser,
        id="specs-xy",
    ),
    pytest.param(
        DATA / "esrf_transmission_exafs" / "DAC6-QMo_ambient_10.1.h5",
        EsrfTransParser,
        id="esrf-transmission",
    ),
    pytest.param(
        DATA / "esrf_fluorescence_id21" / "ID21.h5",
        EsrfFluoParser,
        id="esrf-fluorescence",
    ),
    pytest.param(
        DATA / "oscars_xdi_transmission" / "Fe_XDIFiles_prepared.h5",
        OscarsXdiParser,
        id="oscars-xdi",
    ),
    pytest.param(None, MySpotParser, id="myspot"),
]


@pytest.mark.parametrize("path, parser", FILES)
def test_only_one_parser_reads_each_file(path, parser, tmp_path):
    """The registry of pynxtools finds the right parser, and only that one."""
    path = path or _myspot_file(tmp_path)
    probe = FileProbe.from_path(path)
    assert ParserRegistry(XASReader.file_parsers).identify(probe) is parser
    for other in XASReader.file_parsers:
        if other is not parser:
            result = other.match(probe)
            assert not result
            assert other.__name__ in result.reason


@pytest.mark.parametrize("path, parser", FILES)
def test_each_parser_returns_spectra(path, parser, tmp_path):
    """Each scan is a spectrum with an energy and an intensity array."""
    path = path or _myspot_file(tmp_path)
    reader = parser()
    reader.parse(FileProbe.from_path(path))
    assert reader.data
    for spectrum in reader.data.values():
        assert isinstance(spectrum, ParsedSpectrum)
        assert spectrum.source == path
        energy = spectrum.get_data("energy")
        assert energy.shape == spectrum.get_data("intensity").shape


def test_myspot_energy_is_in_ev(tmp_path):
    """The mySpot energy is written in keV, and the parser gives it in eV."""
    reader = MySpotParser()
    reader.parse(FileProbe.from_path(_myspot_file(tmp_path)))
    energy = reader.data["scan_9_1"].get_data("energy")
    assert np.allclose(energy, [20000.0, 20100.0, 20200.0])


def test_every_parser_has_a_config_file():
    """pynxtools chooses the config of the parser, so each one must exist."""
    parsers = {
        EsrfFluoParser,
        EsrfTransParser,
        MySpotParser,
        OscarsXdiParser,
        SpecsXYParser,
    }
    assert set(XASReader.file_parsers) == parsers
    assert set(XASReader.parser_configs) == parsers
    for config in XASReader.parser_configs.values():
        assert config.is_file()


def test_file_that_no_parser_reads_gives_an_error(tmp_path):
    """The error names the file, so the user knows which one is wrong."""
    path = tmp_path / "empty.h5"
    with h5py.File(path, "w") as h5_file:
        h5_file.create_group("nothing_here")
    with pytest.raises(UnsupportedFileError, match="empty.h5"):
        XASReader().read(template=Template(), file_paths=(str(path),))


def test_unknown_parser_option_gives_an_error():
    """A misspelled option is not ignored quietly."""
    path = DATA / "specs_xy_aey" / "2023-12-07_ID-39088_LaSrCoO3_BARIS_H2-500C.xy"
    with pytest.raises(ValueError, match="comment_prefix"):
        XASReader().read(
            template=Template(),
            file_paths=(str(path),),
            parser_options={"comment_prefix": "#"},
        )
