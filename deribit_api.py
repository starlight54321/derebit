from mod_logging import logging
import json
import requests
import pathlib
import pandas as pd
from datetime import datetime, UTC, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import matplotlib.pyplot as plt
import time

folder = pathlib.Path("results")
folder.mkdir(parents=True, exist_ok=True)

def save_data(data, filename: pathlib.Path):
    """Sauvegarde les données au format JSON."""
    with filename.open("w") as f:
        json.dump(data, f, indent=4)

def load_data(filename: pathlib.Path):
    """Charge les données depuis un fichier JSON."""
    try:
        with filename.open("r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {"timestamp": None, "data": []}

class DeribitAPI:
    base_url = "https://www.deribit.com/api/v2"
    session_timeout = 3
    max_workers = 1

    def __init__(self) -> None:
        ts = str(datetime.now(UTC))
        self.ticker_data = {"timestamp": ts, "data": []}
        self.ticker_details_data = {"timestamp": ts, "data": {}}
        # parent_folder = pathlib.Path(__file__).resolve().parent

    _thread_local = threading.local()
    def get_session(self) -> requests.Session:
        """Retourne une session HTTP propre au thread."""
        if not hasattr(self._thread_local, "session"):
            self._thread_local.session = requests.Session()
        return self._thread_local.session

    def get_ticker_data(self, ticker: str) -> None:
        """
        Récupère la liste des instruments disponibles
        pour une devise donnée.
        """
        # https://www.deribit.com/api/v2/public/get_instruments?currency={ticker}&kind=option&expired=false
        url = f"{self.base_url}/public/get_instruments"
        params = {"currency": ticker, "kind": "option", "expired": "false"}
        self.ticker_data['ticker'] = ticker
        try:
            session = self.get_session()
            response = session.get(url, params=params, verify=True, timeout=self.session_timeout)
            response.raise_for_status()
            logging.info(f"La requête à destination de {url} a réussi pour {params}")
            result = response.json().get("result", None)
        except Exception as e:
            logging.info(f"La requête à destination de {url} a échoué pour {params}. Code {response.status_code}. Message {response.reason}.")
            result = None
        self.ticker_data['data'] = result

    def get_instrument(self, instrument_name: str) -> None:
        """
        Récupère les données ticker d'un instrument Deribit.
        """
        # https://www.deribit.com/api/v2/public/ticker?instrument_name={instrument_name}
        url = f"{self.base_url}/public/ticker"
        params = {"instrument_name": instrument_name}
        result = None
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                session = self.get_session()
                response = session.get(url, params=params, verify=True, timeout=self.session_timeout)
                response.raise_for_status()
                logging.info(f"La requête à destination de {url} a réussi pour {instrument_name}")
                result = response.json().get('result', None)
                if result is not None:
                    break
            except Exception as e:
                logging.info(f"La requête à destination de {url} a échoué pour {instrument_name}")
                result = None
            if attempt < max_retries:
                wait_time = 2 ** (attempt - 1)
                time.sleep(wait_time)
        self.ticker_details_data['data'][instrument_name] = result

    def get_each_instrument(self) -> None:
        """
        Récupère les données de chaque instrument en parallèle.
        """
        instruments = self.ticker_data.get("data", [])
        if not instruments:
            logging.warning("Aucun instrument à traiter.")
            return
        instrument_names = [instrument["instrument_name"] for instrument in instruments if instrument.get("instrument_name")]
        workers = min(self.max_workers, len(instrument_names))
        logging.info(f"Récupération de {len(instrument_names)} instruments avec {workers} workers.")
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(instrument_names))) as executor:
            futures = {executor.submit(self.get_instrument, instrument_name): instrument_name for instrument_name in instrument_names}
            for future in as_completed(futures):
                name = futures[future]
                try:
                    future.result()
                except Exception:
                    pass

def get_data(ticker: str, offline: bool = False) -> DeribitAPI:
    """
    Récupère les données Deribit ou les charge depuis les fichiers locaux.
    """
    ticker_data_path = folder / pathlib.Path('ticker_data.json')
    ticker_details_data_path = folder / pathlib.Path('ticker_details_data.json')
    deribit = DeribitAPI()
    if offline:
        logging.info("Mode offline activé.")
        deribit.ticker_data = load_data(ticker_data_path)
        deribit.ticker_details_data = load_data(ticker_details_data_path)
    else:
        deribit.get_ticker_data(ticker)
        save_data(deribit.ticker_data, ticker_data_path)
        deribit.get_each_instrument()
        save_data(deribit.ticker_details_data, ticker_details_data_path)
    return deribit

def filter_and_merge(deribit: DeribitAPI, day_period: int) -> pd.DataFrame:

    df_ticker = pd.DataFrame(deribit.ticker_data.get('data', {}))
    if df_ticker.empty: return pd.DataFrame()

    columns_ticker = ['instrument_name', 'strike', 'option_type', 'creation_timestamp', 'expiration_timestamp']    
    now = datetime.now(UTC)
    limit = datetime.now(UTC) + timedelta(days=day_period)
    expiration_dates = pd.to_datetime(df_ticker["expiration_timestamp"], unit="ms", utc=True)
    mask = (expiration_dates >= now) & (expiration_dates <= limit)
    df_ticker_filtered = df_ticker.loc[mask, columns_ticker].copy()
    unique_dates = expiration_dates.loc[mask].drop_duplicates().sort_values()
    logging.info(f"Expirations sélectionnées pour <= {day_period} jours :\n{unique_dates.to_string(index=False)}")

    df_ticker_details = pd.json_normalize(deribit.ticker_details_data.get('data', {}).values())
    if df_ticker_details.empty: return pd.DataFrame()

    columns_ticker_details = ['instrument_name', 'open_interest', 'index_price', 'greeks.delta', 'greeks.gamma']
    df_ticker_details_filtered = df_ticker_details[columns_ticker_details].copy()

    df_merge = df_ticker_filtered.merge(df_ticker_details_filtered, on="instrument_name", how="inner")

    df_merge["sign"] = df_merge["option_type"].map({"call": 1, "put": -1})
    df_merge["gex"] = (df_merge["sign"] * df_merge["open_interest"] * df_merge["greeks.gamma"] * df_merge["index_price"] ** 2) * 0.01
    df_merge["dex"] = (df_merge["open_interest"] * df_merge["greeks.delta"] * df_merge["index_price"] ** 2) * 0.01

    # Note :
    # Gamma is always positive
    # Delta is already signed
    return df_merge

def plot_ex(spot, ex_by_strike, exposition_name, day_period):
    """
    Génère le graphique d'exposition par strike.
    """
    # Filtrer autour du spot pour la lisibilité (comme dans le screenshot)
    window = ex_by_strike[(ex_by_strike.index >= spot * 0.80) & (ex_by_strike.index <= spot * 1.20)]
    fig, ax = plt.subplots(figsize=(12, 6), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")
    colors = ["#3b82f6" if v >= 0 else "#ef4444" for v in window.values]
    ax.bar(window.index.astype(str), window.values / 1e6, color=colors, width=0.8)
    ax.axhline(0, color="white", linewidth=0.8)
    ax.set_ylabel(f"{exposition_name} ($M)", color="white")
    ax.tick_params(colors="white", rotation=45)
    for spine in ax.spines.values():
        spine.set_visible(False)
    total_gex = ex_by_strike.sum() / 1e6
    ax.set_title(f"{exposition_name} · Exposition {total_gex:+.1f}M$ - Expiration <= {day_period} days", color="white", fontsize=16, loc="left")
    plt.tight_layout()
    date = datetime.now(UTC).strftime("%Y-%m-%d")
    fig_path = folder / pathlib.Path(f"{date}_D{day_period}_{exposition_name}_chart.png")
    plt.savefig(fig_path, dpi=100, facecolor="#0d1117")
    return fig

def process_by_day(deribit: DeribitAPI, day_period: int):
    """Calcule et affiche les expositions DEX/GEX pour une échéance maximale donnée."""
    df_merge = filter_and_merge(deribit, day_period)
    if df_merge.empty:
        logging.warning(f"Aucune donnée disponible pour une échéance de {day_period} jours.")
        return None, None
    dex_by_strike = df_merge.groupby("strike")["dex"].sum().sort_index()
    gex_by_strike = df_merge.groupby("strike")["gex"].sum().sort_index()
    spot = df_merge["index_price"].median()
    figA = plot_ex(spot, dex_by_strike, "DEX", day_period)
    figB = plot_ex(spot, gex_by_strike, "GEX", day_period)
    return figA, figB

if __name__ == "__main__":
    deribit = get_data("BTC", offline=False)
    figDex1, figGex1 = process_by_day(deribit, 1)
    figDex7, figGex7 = process_by_day(deribit, 7)
    # figDexX, figGexX = process_by_day(deribit, X) => Autre exemple pour afficher sur une plage de X jours.
    plt.show()