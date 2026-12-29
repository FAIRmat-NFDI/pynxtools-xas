# Supported file formats

Here you can learn which measurement setups and file formats `pynxtools-xas` currently supports, and which NeXus application definition each maps to.

Several of the supported formats are HDF5 files with the same `.h5` extension, so the file name alone does not tell which format a file has. For this reason, pynxtools **looks at the content of each file**: every parser checks whether the file has the structure of its own format, and exactly one parser must accept the file. If no parser accepts a file, the conversion stops with an error that explains, for each parser, why it did not accept the file. If you would rather skip such files, add `--skip-unsupported` to the command. The conversion then goes on and only gives a warning for each skipped file.

Each parser comes with its own config file, which describes how its data is written into the NeXus application definition listed in the table below. If you give your own config file with `-c`, it is used instead. Because one conversion can use only one config file, files that need different config files cannot be converted together. For example, convert an `.xy` file and an ESRF `.h5` file in two separate runs, or give one config file for both with `-c`.

| Source | File | NeXus definition | Notes |
|---|---|---|---|
| SPECS (SpecsLabProdigy) | `.xy` | `NXxas` | Electron-yield (AEY/TEY) spectra; reuses `pynxtools-xps`' XY parsing. |
| ESRF BM23 (transmission EXAFS) | `.h5` | `NXxas_trans` | Raw beamline scans; energy + `i0`/`itrans`/`iref` transmission channels. |
| ESRF ID21 (fluorescence µXANES) | `.h5` | `NXxas` | Two Bliss export layouts: the `avg_energy` + `avg_<element>_<line>` convention (element/edge inferred from the emission line) and the older `plotselect` convention (energy/signal read from the entry's own `plotselect` NXdata; when its signal is a bare detector such as a diode that names no element, element/edge are propagated from a sibling averaged scan in the same file). Energy is normalized keV→eV. |
| OSCARS XDI-derived | `.h5` | `NXxas_trans` | XDI-style transmission XAS pre-shaped close to NeXus. |
| BESSY II mySpot (transmission) | `.h5` | `NXxas_trans` | Bliss/SPEC-numbered scans; `dcm_p_energy` energy axis. |

Test data for each format is available [in the `tests/data`
folder](https://github.com/FAIRmat-NFDI/pynxtools-xas/tree/main/tests/data).

## Running a conversion

The reader is invoked through the `pynx convert` CLI with `--reader xas` and the target application definition. For example:

```console
# SPECS .xy -> NXxas
user@box:~$ pynx convert "2023-12-07_ID-39088_LaSrCoO3_BARIS_H2-500C.xy" --reader xas --nxdl NXxas --output xas_example.nxs

# ESRF BM23 transmission .h5 -> NXxas_trans
user@box:~$ pynx convert "DAC6-QMo_ambient_10.1.h5" --reader xas --nxdl NXxas_trans --output esrf_example.nxs

# ESRF ID21 fluorescence .h5 -> NXxas
user@box:~$ pynx convert "LUCNJH18_poi28997_35602.h5" --reader xas --nxdl NXxas --output id21_example.nxs
```

An ELN file (`.yaml`/`.yml`) can be supplied alongside the data file to provide metadata that the raw file does not carry (e.g. sample, element, edge for the mySpot scans).

## Parser options

Some SPECS XY files are written in a slightly different way, for example with another comment character or with more header lines. For such files, the SPECS XY parser has two options. The option `commentprefix` sets the text at the start of each comment line, which is `#` by default. The option `n_headerlines` sets the number of header lines in each data block, which is `14` by default.

You can set these options in the `parser-options` section of a params file:

```yaml
dataconverter:
  reader: xas
  nxdl: NXxas
  parser-options:
    n_headerlines: 14
```

On the command line, you give the same option with `--parser-option`, for example `--parser-option n_headerlines=14`.
