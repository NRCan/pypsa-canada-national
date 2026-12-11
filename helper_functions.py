import io
import json
import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from urllib.request import urlopen

import geopandas as gpd
import pandas as pd
import requests
from shapely import LineString, Point


class DownloadInfoTypes(Enum):
    CENSUS_MAP = 1
    CENSUS_POPULATION = 2
    CODERS = 3
    HYDRO = 4
    GRFR = 5
    HYDRO_RESERVOIR = 6
    CANVEC = 7
    GHG = 8
    CER_EUD = 9


@dataclass
class DownloadInfo:
    type: DownloadInfoTypes  # Enum to specify type
    file: str  # Raw name of the file to download
    url: str  # URL for automatic download the file from
    output_path: Path  # Location of the endpoint of the data
    output_file_name: list[str]  # Expected output files, relative to output_path
    manual_url: str  # URL for manual download if automatic download fails
    data_year: int = 0  # Year of the data (for the GRFR data)


CENSUS_MAP_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.CENSUS_MAP,
    file="lcd_000b21a_e.zip",
    url="https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer/4/query",
    output_path=Path("data/map_files/census_map"),
    output_file_name=[
        "lcd_000b21a_e.shp",
        "lcd_000b21a_e.shx",
        "lcd_000b21a_e.dbf",
        "lcd_000b21a_e.prj",
    ],
    manual_url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/files-fichiers/lcd_000b21a_e.zip",
)

CENSUS_POPULATION_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.CENSUS_POPULATION,
    file="98-401-X2021004_eng_CSV.zip",
    url="https://api.statcan.gc.ca/census-recensement/profile/sdmx/rest/data/STC_CP,DF_CD/A5..1.1.1?format=csv",
    output_path=Path("data/census_population"),
    output_file_name=[
        "98-401-X2021004_English_CSV_data.csv",
        "min_98-401-X2021004_English_CSV_data.csv",
    ],
    manual_url="https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger/comp/GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=004",
)
CODERS_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.CODERS,
    file="",
    url="https://api.sesit.ca",
    output_path=Path("CODERS"),
    output_file_name=[],
    manual_url="",
)

HYDRO_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.HYDRO,
    file="riv_pfaf_7_MERIT_Hydro_v07_Basins_v01.zip",
    url="",
    output_path=Path("data/map_files/MERIT_basin"),
    output_file_name=[
        "riv_pfaf_7_MERIT_Hydro_v07_Basins_v01.cpg",
        "riv_pfaf_7_MERIT_Hydro_v07_Basins_v01.dbf",
        "riv_pfaf_7_MERIT_Hydro_v07_Basins_v01.prj",
        "riv_pfaf_7_MERIT_Hydro_v07_Basins_v01.shp",
        "riv_pfaf_7_MERIT_Hydro_v07_Basins_v01.shx",
    ],
    manual_url="https://drive.google.com/drive/folders/1FAZ70JTeDfz8O6wKgqiTPXWX-wy44XwR",
)

GRFR_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.GRFR,
    file="output_pfaf_07_DATA_YEAR.nc",
    url="https://g-9d078a.0f1d28.a567.data.globus.org/",
    output_path=Path("data/map_files/GRFR"),
    output_file_name=["output_pfaf_07_DATA_YEAR.nc"],
    manual_url="",
)

HYDRO_RESERVOIR_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.HYDRO_RESERVOIR,
    file="2510015-eng.zip",
    url="https://www150.statcan.gc.ca/n1/tbl/csv/25100015-eng.zip",
    output_path=Path("data/statscan_powergen"),
    output_file_name=["25100015.csv", "25100015_MetaData.csv"],
    manual_url="https://www150.statcan.gc.ca/n1/tbl/csv/25100015-eng.zip",
)

CANVEC_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.CANVEC,
    file="canvec_50K_CA_Res_MGT_shp.zip",
    url="https://ftp.maps.canada.ca/pub/nrcan_rncan/vector/canvec/shp/Res_MGT/canvec_50K_CA_Res_MGT_shp.zip",
    output_path=Path("data/map_files/CANVEC"),
    output_file_name=[
        "canvec_50K_CA_Res_MGT/power_line_1.shp",
        "canvec_50K_CA_Res_MGT/power_line_1.shx",
        "canvec_50K_CA_Res_MGT/power_line_1.dbf",
        "canvec_50K_CA_Res_MGT/power_line_1.prj",
    ],
    manual_url="https://ftp.maps.canada.ca/pub/nrcan_rncan/vector/canvec/shp/Res_MGT/canvec_50K_CA_Res_MGT_shp.zip",
)

GHG_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.GHG,
    file="PDGES-GHGRP-GHGEmissionsGES-2004-Present.csv",
    url="https://data-donnees.az.ec.gc.ca/api/file?path=%2Fsubstances%2Fmonitor%2Fgreenhouse-gas-reporting-program-ghgrp-facility-greenhouse-gas-ghg-data%2FPDGES-GHGRP-GHGEmissionsGES-2004-Present.csv",
    output_path=Path("data/emission_data"),
    output_file_name=["PDGES-GHGRP-GHGEmissionsGES-2004-Present.csv"],
    manual_url="https://data-donnees.az.ec.gc.ca/api/file?path=%2Fsubstances%2Fmonitor%2Fgreenhouse-gas-reporting-program-ghgrp-facility-greenhouse-gas-ghg-data%2FPDGES-GHGRP-GHGEmissionsGES-2004-Present.csv",
)

CER_EUD_DINFO: DownloadInfo = DownloadInfo(
    type=DownloadInfoTypes.CER_EUD,
    file="end-use-demand-2026.csv",
    url="https://www.cer-rec.gc.ca/open/energy/energyfutures2026/end-use-demand-2026.csv",
    output_path=Path("data/CER_data"),
    output_file_name=["end-use-demand-2026.csv"],
    manual_url="https://www.cer-rec.gc.ca/open/energy/energyfutures2026/end-use-demand-2026.csv",
)


def CODERS_pull(request, key, url=None, type="json") -> pd.DataFrame:
    download_info = CODERS_DINFO
    df = pd.DataFrame()

    if url == None:
        with urlopen(f"{download_info.url}/{request}?key={key}") as response:
            response_content = response.read()
    else:
        with urlopen(f"{download_info.url}/{request}?{url}&key={key}") as response:
            response_content = response.read()
    if type == "json":
        json_response = json.loads(response_content)
        df = pd.json_normalize(json_response)
    elif type == "csv":
        df = pd.read_csv(io.BytesIO(response_content))
    return df


def outputs_exists(output_files: list[Path], download_info: DownloadInfo) -> bool:
    # The full archive and the API provide alternative population datasets.
    if download_info.type == DownloadInfoTypes.CENSUS_POPULATION:
        return any(path.is_file() for path in output_files)
    return all(path.is_file() for path in output_files)


def try_download(download_info: DownloadInfo) -> None:
    cwd = os.getcwd()
    data_path = Path(cwd, "data")
    output_path = Path(cwd, download_info.output_path)

    output_files = [
        output_path / name.replace("DATA_YEAR", str(download_info.data_year))
        for name in download_info.output_file_name
    ]

    # Check if the required output files already exist
    # if outputs_exists(output_files, download_info):
    if all(path.is_file() for path in output_files):
        existing_files = [
            str(path.relative_to(output_path))
            for path in output_files
            if path.is_file()
        ]
        print(
            f"Output files already exist in {output_path}: {existing_files}. Skipping download."
        )
        return

    # Make it if it doesn't exist
    os.makedirs(output_path, exist_ok=True)

    # Reuse a previously downloaded file or archive.
    if os.path.isfile(data_path / download_info.file):
        print(f"{data_path}/{download_info.file} already exists. Skipping download.")
        if download_info.type in (
            DownloadInfoTypes.GRFR,
            DownloadInfoTypes.CER_EUD,
            DownloadInfoTypes.GHG,
        ):
            print(f"Copying {download_info.file} to {output_path}/{download_info.file}")
            shutil.copy(
                data_path / download_info.file, output_path / download_info.file
            )
        else:
            unzip(data_path / download_info.file, output_path)
        return

    try:
        match download_info.type:
            # Special case download
            case DownloadInfoTypes.CENSUS_MAP:
                stat_can_census_map_download()
                unzip(output_path, output_path)
            case DownloadInfoTypes.CENSUS_POPULATION:
                population_data = pd.read_csv(download_info.url)
                population_data.to_csv(
                    output_path / ("min_" + download_info.output_file_name[0]),
                    encoding="latin-1",
                    index=False,
                )

            # Just download file/csv and put in output_path
            case (
                DownloadInfoTypes.GRFR
                | DownloadInfoTypes.CER_EUD
                | DownloadInfoTypes.GHG
            ):
                download_file(download_info.url, output_path / download_info.file)
                print(
                    f"Downloaded {download_info.file} to {output_path}/{download_info.file}"
                )
            # case DownloadInfoTypes.GHG:
            #     download_file(download_info.url, output_path / download_info.file)
            # case DownloadInfoTypes.CER_EUD:
            #     download_file(download_info.url, output_path / download_info.file)

            # Download file and unzip (usually more than one file)
            case DownloadInfoTypes.HYDRO_RESERVOIR | DownloadInfoTypes.CANVEC:
                download_file(download_info.url, data_path / download_info.file)
                unzip(data_path / download_info.file, output_path)
            # case DownloadInfoTypes.CANVEC:
            #     download_file(download_info.url, data_path / download_info.file)
            #     unzip(data_path / download_info.file, output_path)

            # case DownloadInfoTypes.CODERS:
            #     df = CODERS_pull(download_info.file)
            #     df.to_csv(output_path / download_info.output_file_name, index=False)
            # case DownloadInfoTypes.HYDRO:
            case _:
                raise NotImplementedError(
                    f"Automatic download for {download_info.type} is not implemented. Please download manually"
                )
    except (requests.RequestException, OSError) as exc:
        message = (
            f"Download failed: {exc}\n"
            f"Download the file manually from:\n{download_info.manual_url}\n"
            f"Save it here:\n{os.path.join(data_path, download_info.file)}\n"
            "Then rerun this cell."
        )
        print(message)
        raise RuntimeError(message) from exc


def download_file(url: str, output_file_path: Path):
    temporary_path = None
    os.makedirs(output_file_path.parent, exist_ok=True)
    print(f"Downloading {url}...")
    with requests.get(url, stream=True, timeout=(10, 120)) as response:
        response.raise_for_status()
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=output_file_path.parent,
            suffix=".part",
            delete=False,
        ) as file:
            temporary_path = file.name
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)

    if os.path.getsize(temporary_path) == 0:
        raise OSError("The downloaded file is empty.")

    os.replace(temporary_path, output_file_path)
    print(f"Download complete: {output_file_path}")


def unzip(output_path: Path, extract_to: Path):
    if extract_to is None:
        return

    if not os.path.isfile(output_path):
        raise FileNotFoundError(
            f"Archive missing: {output_path}. "
            "Download it manually into this location and rerun the cell."
        )
    if not zipfile.is_zipfile(output_path):
        raise zipfile.BadZipFile(
            f"{output_path} is not a valid ZIP file. "
            "Replace it with a manually downloaded ZIP and rerun the cell."
        )

    print(f"Extracting {output_path}")
    try:
        os.makedirs(extract_to, exist_ok=True)
        with zipfile.ZipFile(output_path, "r") as archive:
            archive.extractall(extract_to)
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise RuntimeError(
            f"Extraction failed for {output_path}: {exc}. "
            f"Extract it manually into {os.path.abspath(extract_to)}."
        ) from exc
    print(f"Extracted to {extract_to}")


def stat_can_census_map_download():
    # Special download for Statistics Canada Census Division boundaries
    from urllib.error import HTTPError
    from urllib.parse import urlencode
    from urllib.request import urlopen

    download_info = CENSUS_MAP_DINFO
    url = download_info.url
    output_path = download_info.output_path

    census_map_features = []
    page_size = 1
    offset = 0
    while True:
        params = {
            "where": "1=1",
            "outFields": "CDUID,DGUID,CDNAME,CDTYPE,LANDAREA,PRUID",
            "returnGeometry": "true",
            "outSR": "3347",
            "geometryPrecision": "3",
            "f": "geojson",
            "resultRecordCount": page_size,
            "resultOffset": offset,
        }
        try:
            with urlopen(f"{url}?{urlencode(params)}", timeout=60) as response:
                page = json.load(response)
        except HTTPError as error:
            if error.code != 500:
                raise
            params["maxAllowableOffset"] = "50"
            with urlopen(f"{url}?{urlencode(params)}", timeout=60) as response:
                page = json.load(response)

        if "error" in page:
            raise RuntimeError(f"Statistics Canada boundary API error: {page['error']}")

        page_features = page.get("features", [])
        if not page_features:
            break

        census_map_features.extend(page_features)
        offset += len(page_features)
        if len(page_features) < page_size:
            break

    if len(census_map_features) != 293:
        raise ValueError(
            f"Expected 293 Census Divisions, received {len(census_map_features)}"
        )

    census_map = gpd.GeoDataFrame.from_features(census_map_features, crs="EPSG:3347")
    census_map.to_file(
        os.path.join(output_path, "lcd_000b21a_e.shp"),
        driver="ESRI Shapefile",
        encoding="UTF-8",
    )


# Function to create geopandas dataframe of points at each node
def mapPoints(data):  # given a dataframe with one set of lon/lat co-ords
    geometry = [Point(xy) for xy in zip(data["longitude"], data["latitude"])]
    geo_df = gpd.GeoDataFrame(
        data, crs={"init": "EPSG:4326"}, geometry=geometry
    ).to_crs("EPSG:4326")
    return geo_df


# Function to create geopandas dataframe with lines between nodes,
def mapLines(data):  # given a dataframe with 2 sets of lon/lat co-ords
    geometry = [LineString(xy) for xy in zip(data.geometry_1, data.geometry_2)]
    geo_df = gpd.GeoDataFrame(data, crs={"init": "EPSG:4326"}, geometry=geometry)
    return geo_df  # returns a geopandas dataframe with the line geometries assigned


def read_api_key(path):
    with open(os.path.join(path, "api_key.txt"), "r") as file:
        return file.read()
