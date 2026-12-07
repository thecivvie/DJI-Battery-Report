# DJI Battery Report

Tools for syncing DJI Fly flight records from an iPhone and generating battery rotation reports. The reports summarize battery flight counts, charge cycles, dates of use, and other battery details parsed from the flight records. Batteries with the lowest reported cycle count are marked **USE NEXT** to help balance pack use.

## Requirements

- macOS
- Python 3.12
- An iPhone with DJI Fly flight records, connected, unlocked, and trusted by the Mac
- `idevice_id` and `afcclient` command-line tools
- [`djirecord`](https://github.com/robottwo/djirecord) installed in `~/.venvs/djirecord/`
- A DJI API key exported as `DJI_API_KEY`
- Optional: ReportLab for PDF output

The scripts expect to be installed in your home directory as `~/dji.sh` and `~/dji-battery-report.py`. The shell script adds `~/.venvs/djirecord/bin` to `PATH` and calls the Python script at that location.

## Setup

1. Install Python 3.12 and the `idevice_id` and `afcclient` tools. Install and configure `djirecord` according to its project documentation.
2. Place both scripts in your home directory and make them executable:

   ```sh
   chmod +x ~/dji.sh ~/dji-battery-report.py
   ```

3. Set your DJI API key in the shell where you will run the script:

   ```sh
   export DJI_API_KEY='your-key'
   ```

4. (Optional) Install ReportLab to enable PDF reports:

   ```sh
   python3.12 -m pip install --user reportlab
   ```

## Usage

Connect and unlock the iPhone, then run:

```sh
~/dji.sh
```

The wrapper copies new `FlightRecord_*.txt` files from DJI Fly's `Documents/FlightRecords` folder into `~/DJI-FlightRecords`, then generates reports in `~/DJI-Battery-Reports`.

To process flight record text files already in a directory, run the Python script directly:

```sh
DJI_API_KEY='your-key' python3.12 ~/dji-battery-report.py /path/to/flight-records
```

The output includes dated TXT and CSV reports. A PDF is also created when ReportLab is installed. The battery name mapping is stored in `~/.dji-battery-names.json` so friendly names remain consistent between runs.

## Notes

- Keep `DJI_API_KEY` private; do not commit it or paste it into public issue reports.
- The output depends on the information available in each flight record and the output from `djirecord`. Some fields may be missing when records lack that data or cannot be parsed.
- This is an independent community utility and is not affiliated with, endorsed by, or supported by DJI.

## License

Released under the MIT License. See [LICENSE](LICENSE).
# DJI Battery Report

Tools for syncing DJI Fly flight records from an iPhone and generating battery rotation reports. The reports summarize battery flight counts, charge cycles, dates of use, and other battery details parsed from the flight records. Batteries with the lowest reported cycle count are marked **USE NEXT** to help balance pack use.

## Requirements

- macOS
- Python 3.12
- An iPhone with DJI Fly flight records, connected, unlocked, and trusted by the Mac
- `idevice_id` and `afcclient` command-line tools
- [`djirecord`](https://github.com/robottwo/djirecord) installed in `~/.venvs/djirecord/`
- A DJI API key exported as `DJI_API_KEY`
- Optional: ReportLab for PDF output

The scripts expect to be installed in your home directory as `~/dji.sh` and `~/dji-battery-report.py`. The shell script adds `~/.venvs/djirecord/bin` to `PATH` and calls the Python script at that location.

## Setup

1. Install Python 3.12 and the `idevice_id` and `afcclient` tools. Install and configure `djirecord` according to its project documentation.
2. Place both scripts in your home directory and make them executable:

   ```sh
   chmod +x ~/dji.sh ~/dji-battery-report.py
   ```

3. Set your DJI API key in the shell where you will run the script:

   ```sh
   export DJI_API_KEY='your-key'
   ```

4. (Optional) Install ReportLab to enable PDF reports:

   ```sh
   python3.12 -m pip install --user reportlab
   ```

## Usage

Connect and unlock the iPhone, then run:

```sh
~/dji.sh
```

The wrapper copies new `FlightRecord_*.txt` files from DJI Fly's `Documents/FlightRecords` folder into `~/DJI-FlightRecords`, then generates reports in `~/DJI-Battery-Reports`.

To process flight record text files already in a directory, run the Python script directly:

```sh
DJI_API_KEY='your-key' python3.12 ~/dji-battery-report.py /path/to/flight-records
```

The output includes dated TXT and CSV reports. A PDF is also created when ReportLab is installed. The battery name mapping is stored in `~/.dji-battery-names.json` so friendly names remain consistent between runs.

## Notes

- Keep `DJI_API_KEY` private; do not commit it or paste it into public issue reports.
- The output depends on the information available in each flight record and the output from `djirecord`. Some fields may be missing when records lack that data or cannot be parsed.
- This is an independent community utility and is not affiliated with, endorsed by, or supported by DJI.

## License

Released under the MIT License. See [LICENSE](LICENSE).
