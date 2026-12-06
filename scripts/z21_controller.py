#!/usr/bin/env python3
"""
z21-Terminal - Controller interattivo da terminale per locomotive via Z21.

Nota: Può coesistere con JMRI. In caso di problemi, riavviare Z21 o JMRI.

Comandi tastiera:
    w       - Aumenta velocità (+5)
    s       - Diminuisci velocità (-5)
    \       - Velocità 0 (stop immediato)
    1-9     - Velocità 10%-90%
    0       - Velocità 100% (massima)
    SPACE   - STOP graduale (solo questa loco)
    TAB     - EMERGENCY STOP toggle (on: toglie corrente / off: riaccende)
    r       - Cambia direzione (avanti/indietro)
    l       - Lista locomotive/consist disponibili
    c       - Cambia locomotiva
    f       - Rileggi lo stato delle funzioni
    h       - Help comandi
    q       - Quit

Uso:
    python z21_controller.py [address]

    Se non specifichi address, ti chiederà quale locomotiva controllare.
"""

import sys
import time
import threading
import select
import tty
import termios
import subprocess
from typing import Optional, Dict

sys.path.insert(0, '/Users/riccardosallusti/Documents/_PROGETTI/z21-Terminal/scripts')
sys.path.insert(0, '/Users/riccardosallusti/Documents/_PROGETTI/z21-Terminal/backend')
from z21 import Z21
from config_loader import stored_document
from services.data_db import DataDB

# Simboli: uno per significato, col colore accanto (verde ok, rosso errore, giallo avviso)
OK = "\033[92m✔\033[0m"
ERR = "\033[91m✖\033[0m"
WARN = "\033[93m⚠\033[0m"
HEAD = "\033[90m▸\033[0m"


def load_locomotives(document: Dict) -> Dict[int, dict]:
    """Locomotive dalla configurazione salvata: nome ed etichette delle funzioni."""
    locomotives = {}

    for addr_str, loco in document.get('locomotives', {}).items():
        try:
            address = int(addr_str)
        except (TypeError, ValueError):
            continue

        functions = {}
        for func in loco.get('functions') or []:
            num = int(func.get('number', 0))
            functions[num] = {
                'label': func.get('label') or f"F{num}",
                'lockable': func.get('lockable', True)
            }

        locomotives[address] = {
            'name': loco.get('name') or str(address),
            'functions': functions
        }

    return locomotives


def load_consists(document: Dict, locomotives: Dict[int, dict]) -> Dict[int, Dict]:
    """Consist dalla configurazione salvata, nella forma che il resto del file legge."""
    consists = {}

    for addr_str, consist in document.get('consists', {}).items():
        try:
            consist_address = int(addr_str)
        except (TypeError, ValueError):
            continue

        locos = []
        for role in ('lead', 'rear'):
            target = consist.get(f'{role}_address')
            if not target:
                continue
            target = int(target)
            locos.append({
                'address': target,
                'role': role,
                'name': locomotives.get(target, {}).get('name', str(target))
            })

        consists[consist_address] = locos

    return consists


def load_consist_modes(consists: Dict[int, Dict]) -> Dict[int, bool]:
    """
    Virtuale (True) o DCC (False) per ogni consist.

    Letto dalla tabella consist_state, la stessa riga su cui ramifica
    z21_manager.set_speed, così CLI e backend non possono divergere. Una riga
    mancante vale virtuale, il default che applica il backend.
    """
    modes = {}

    for consist_address in consists:
        try:
            state = DataDB.get_consist_state(consist_address)
            modes[consist_address] = bool(state.get('virtual_mode', True))
        except Exception as e:
            print(f"Warning: state of consist {consist_address} unavailable, assuming virtual: {e}")
            modes[consist_address] = True

    return modes


class LocoController:
    """Controller interattivo per locomotive."""

    def __init__(self, address: Optional[int] = None):
        self.z21 = Z21(verbose=False)  # Disabilita messaggi debug Z21
        self.address = address
        self.speed = 0
        self.forward = True
        self.running = True
        self.max_speed = 126
        self.track_power_on = True  # Stato corrente binari

        # Virtual consist support
        self.is_virtual_consist = False
        self.lead_address = None
        self.rear_address = None

        # Polling configuration
        self.last_poll = time.time()
        self.poll_interval = 0.5  # Sincronizza ogni 500ms
        self.sync_movement = False  # Disabilita sync velocità/direzione (conflitto con JMRI throttle)
        self.last_command_time = 0  # Timestamp ultimo comando inviato
        self.command_cooldown = 2.0  # Cooldown 2 secondi dopo comando prima di sincronizzare

        # Verify Z21 connection
        print("\n" + "="*60)
        print("z21-Terminal - INTERACTIVE CONTROLLER")
        print("="*60)

        serial = self.z21.get_serial_number()
        if not serial:
            print(f"\n{ERR} ERROR: Z21 not reachable!")
            print("   Check:")
            print("   - Z21 powered on and connected")
            print("   - Correct IP (192.168.1.111)")
            print("   - Network working")
            sys.exit(1)

        # Locomotive, consist e modalità vengono tutti dal database
        print("\nLoading roster from the database...")
        try:
            document = stored_document()
            if not document:
                raise RuntimeError("No configuration document stored in database")
        except RuntimeError as e:
            print(f"\n{ERR} ERROR: cannot read the roster from the database: {e}")
            print("   The roster lives in the Postgres database (DATABASE_URL in backend/.env).")
            print("   config.seed.json is not used here: it would drive the wrong addresses.")
            sys.exit(1)
        self.locomotives = load_locomotives(document)
        self.consists = load_consists(document, self.locomotives)
        self.consist_modes = load_consist_modes(self.consists)

        # Create complete address list with consists
        self.all_addresses = {}
        for addr, loco_data in self.locomotives.items():
            self.all_addresses[addr] = loco_data['name']

        for consist_num, locos in self.consists.items():
            if locos:
                loco_names = " + ".join([l['name'].split()[0] for l in locos[:2]])
                self.all_addresses[consist_num] = f"CONSIST {consist_num} ({loco_names})"

        # Marca le locomotive in consist e ricorda a quale consist appartiene ognuna
        self.loco_consist = {}
        for consist_num, locos in self.consists.items():
            for loco in locos:
                addr = loco['address']
                self.loco_consist[addr] = consist_num
                if addr in self.all_addresses:
                    self.all_addresses[addr] += f" [IN CONSIST {consist_num}]"

        # Function states (local tracking)
        self.function_states = {i: False for i in range(29)}  # F0-F28

        print(f"{OK} Loaded {len(self.locomotives)} locomotives and {len(self.consists)} consists")

        if not self.all_addresses:
            print(f"\n{ERR} ERROR: No locomotives found in roster!")
            print("   Check the locomotives in the stored configuration.")
            sys.exit(1)

        if not address:
            self.select_locomotive()
        else:
            # Validate address provided as parameter
            if address not in self.all_addresses:
                print(f"\n{ERR} ERROR: Address {address} not found in roster!")
                print("\nAvailable locomotives and consists:")

                # Show complete list
                consists = {a: self.all_addresses[a] for a in self.consists
                            if a in self.all_addresses}
                in_consist = {a: n for a, n in self.all_addresses.items() if "[IN CONSIST" in n}
                singles = {a: n for a, n in self.all_addresses.items() if a not in consists and a not in in_consist}

                if singles:
                    print(f"\n{HEAD} Single locomotives:")
                    for addr, name in sorted(singles.items()):
                        print(f"  {addr} - {name}")

                if consists:
                    print(f"\n{HEAD} Consists:")
                    for addr, name in sorted(consists.items()):
                        print(f"  {addr} - {name}")

                if in_consist:
                    print(f"\n{WARN}  Locomotives in a consist:")
                    for addr, name in sorted(in_consist.items()):
                        print(f"  {addr} - {name}")

                print("\nUsage: python3 z21_controller.py [address]")
                print(f"   Example: python3 z21_controller.py 1")
                sys.exit(1)

            self.address = address
            self._configure_consist_mode(address)

            # Read actual state from locomotive
            self._sync_function_states()
            print(f"\n{OK} Selected: {self.all_addresses[address]}")

    def _configure_consist_mode(self, address: int):
        """
        Imposta is_virtual_consist, lead_address e rear_address per l'indirizzo scelto.

        Un consist è un consist nella configurazione salvata; se poi le sue locomotive
        si guidino una per una (virtuale) o tramite CV19 (DCC) cambia come arrivano i
        comandi, non cos'è il consist.
        """
        locos = self.consists.get(address, [])
        lead = next((l['address'] for l in locos if l['role'] == 'lead'), None)
        rear = next((l['address'] for l in locos if l['role'] == 'rear'), None)

        if lead and rear:
            self.lead_address, self.rear_address = lead, rear
            if self.consist_modes.get(address, True):
                self.is_virtual_consist = True
                print(f"Virtual consist: lead {lead} and rear {rear} driven separately.")
            else:
                self.is_virtual_consist = False
                print(f"DCC consist (CV19): speed goes to address {address} only.")
        else:
            # Loco singola, o un consist senza entrambe le estremità
            self.is_virtual_consist = False
            self.lead_address = None
            self.rear_address = None

    def select_locomotive(self):
        """Interactive locomotive selection."""
        print("\n" + "-"*60)
        print("AVAILABLE LOCOMOTIVES AND CONSISTS:")
        print("-"*60)

        # Separate single locos, in-consist, and consists
        singles = {}
        in_consist = {}
        consists = {}

        for addr, name in sorted(self.all_addresses.items()):
            if addr in self.consists:
                consists[addr] = name
            elif "[IN CONSIST" in name:
                in_consist[addr] = name
            else:
                singles[addr] = name

        if singles:
            print(f"\n{HEAD} Single locomotives (not in consist):")
            for addr, name in singles.items():
                print(f"  {addr} - {name}")

        if in_consist:
            print(f"\n{WARN}  Locomotives in a consist:")
            for addr, name in in_consist.items():
                print(f"  {addr} - {name}")

        if consists:
            print(f"\n{HEAD} Consists (control both locos together):")
            for addr, name in consists.items():
                print(f"  {addr} - {name}")

        while True:
            try:
                choice = input("\nSelect locomotive/consist address: ").strip()
                addr = int(choice)
                if addr in self.all_addresses:
                    self.address = addr
                    self._configure_consist_mode(addr)

                    # Reset local function state
                    self.function_states = {i: False for i in range(29)}

                    # Read actual state from locomotive
                    self._sync_function_states()

                    print(f"\n{OK} Selected: {self.all_addresses[addr]}")
                    return
                else:
                    print(f"{ERR} Invalid address {addr}")
            except (ValueError, KeyboardInterrupt):
                print(f"\n{ERR} Invalid input")

    def show_help(self):
        """Show available commands."""
        print("\n" + "="*60)
        print("AVAILABLE COMMANDS")
        print("="*60)
        print("""
SPEED CONTROL:
  w          Increase speed (+5)
  s          Decrease speed (-5)
  \\          Speed 0 (immediate stop)
  1-9        Speed 10%-90%
  0          Speed 100% (maximum)
  SPACE      Gradual STOP (this loco only, with braking)

EMERGENCY:
  TAB        EMERGENCY STOP toggle
             - Power ON  → STOP all + power off
             - Power OFF → Power on

DIRECTION:
  r          Reverse direction (forward ⇄ reverse)

FUNCTIONS (always visible below slider):
  Shift+A    Toggle F0 (first function)
  Shift+B    Toggle F1
  Shift+C    Toggle F2
  ...        ...
  Shift+Z    Toggle F25
  ,          Toggle F26
  .          Toggle F27
  -          Toggle F28
  f          Sync function states (re-read from loco)

OTHER:
  l          List available locomotives
  c          Change locomotive
  h          Show this help
  q          Quit (exit controller)
""")
        input("Press ENTER to continue...")

    def show_status(self):
        """Show current status with slider and functions always visible."""
        direction = "FORWARD ⟶" if self.forward else "REVERSE ⟵"
        speed_pct = round((self.speed / self.max_speed) * 100)

        # Barra velocità
        bar_length = 30
        filled = int((self.speed / self.max_speed) * bar_length)
        bar = "█" * filled + "░" * (bar_length - filled)

        # Tronca nome se troppo lungo
        loco_name = self.all_addresses[self.address]
        if len(loco_name) > 40:
            loco_name = loco_name[:37] + "..."

        # Indicatore stato corrente
        power_indicator = ("\033[92mPOWER\033[0m" if self.track_power_on
                           else "\033[91mOFF\033[0m  ")

        # Appartenenza a un consist: solo la modalità DCC toglie il movimento
        consist_warning = ""
        consist_id = self.loco_consist.get(self.address)
        if consist_id:
            if self.consist_modes.get(consist_id, True):
                consist_warning = f" {WARN} IN CONSIST {consist_id}"
            else:
                consist_warning = f" {WARN} FUNCTIONS ONLY"

        # Status line
        status_line = (f"{loco_name:40s} | "
                      f"{direction:15s} | "
                      f"[{bar}] {speed_pct:3d}% ({self.speed:3d}/126) | {power_indicator}{consist_warning}")

        # Pulisci schermo e ridisegna tutto
        output = "\033[2J\033[H"  # Clear screen e vai a (1,1)
        output += status_line + "\n"
        output += "━" * 120 + "\n"

        # Funzioni
        output += self._render_functions_display()

        output += "━" * 120 + "\n"
        output += "Commands: w/s=±speed  \\=0%  1-0=10-100%  r=reverse  SPACE=stop  TAB=emergency  Shift+A-Z=functions  h=help  q=quit\n"

        print(output, end="", flush=True)

    def _render_functions_display(self) -> str:
        """Renderizza display funzioni."""
        # Determina quali funzioni mostrare
        if "[IN CONSIST" in self.all_addresses.get(self.address, ""):
            function_address = self.address
            loco_data = self.locomotives.get(self.address, {})
            functions = loco_data.get('functions', {})
        elif "CONSIST" in self.all_addresses.get(self.address, ""):
            # Consist: mostra funzioni lead
            consist_locos = self.consists.get(self.address, [])
            lead_address = None
            for loco in consist_locos:
                if loco['role'].lower() == 'lead':
                    lead_address = loco['address']
                    break
            if lead_address:
                loco_data = self.locomotives.get(lead_address, {})
                functions = loco_data.get('functions', {})
            else:
                functions = {}
        else:
            loco_data = self.locomotives.get(self.address, {})
            functions = loco_data.get('functions', {})

        if not functions:
            return "FUNCTIONS: No functions defined for this locomotive\n"

        # Mappa funzioni -> tasti (Shift+A-Z = F0-F25, ,.-=- = F26-F28)
        def get_key_for_func(num):
            if num <= 25:
                return chr(ord('A') + num)  # A-Z
            elif num == 26:
                return ','
            elif num == 27:
                return '.'
            elif num == 28:
                return '-'
            else:
                return f"F{num}"  # F29+ se mai servisse

        output = "FUNCTIONS:\n"

        # Mostra funzioni in 2 colonne, ordine verticale (alto->basso poi prossima colonna)
        sorted_funcs = sorted(functions.items())
        total = len(sorted_funcs)

        # Calcola righe necessarie (arrotonda per eccesso)
        rows = (total + 1) // 2

        for row in range(rows):
            # Prima colonna (indice: row)
            if row < total:
                func1_num, func1_data = sorted_funcs[row]
                func1_state = self.function_states.get(func1_num, False)
                func1_indicator = "\033[92m●\033[0m" if func1_state else "\033[91m○\033[0m"
                func1_key = get_key_for_func(func1_num)
                func1_label = func1_data['label']
                line = f"[{func1_key:2s}] {func1_indicator} F{func1_num:2d}: {func1_label:20s}"
            else:
                line = " " * 35  # Spazio vuoto se non c'è funzione

            # Seconda colonna (indice: row + rows)
            second_idx = row + rows
            if second_idx < total:
                func2_num, func2_data = sorted_funcs[second_idx]
                func2_state = self.function_states.get(func2_num, False)
                func2_indicator = "\033[92m●\033[0m" if func2_state else "\033[91m○\033[0m"
                func2_key = get_key_for_func(func2_num)
                func2_label = func2_data['label']
                line += f"    [{func2_key:2s}] {func2_indicator} F{func2_num:2d}: {func2_label:20s}"

            output += line + "\n"

        return output

    def _sync_function_states(self):
        """Sincronizza stato funzioni dal decoder locomotive (o lead se consist)."""
        # Determina quale address interrogare
        # Check if this address IS a consist (not a loco IN a consist)
        if self.address in self.consists:
            # Per consist, leggi dalla loco lead (funzioni sono sulla loco, non sul consist)
            consist_locos = self.consists.get(self.address, [])
            query_address = None
            for loco in consist_locos:
                if loco['role'].lower() == 'lead':
                    query_address = loco['address']
                    break
            if not query_address:
                print(f"{WARN}  Lead loco not found, function state not synced")
                return
        else:
            # Per loco singola, leggi direttamente (anche se è in un consist)
            query_address = self.address

        # Interroga locomotiva
        loco_info = self.z21.get_loco_info(query_address)

        if loco_info and 'functions' in loco_info:
            # Aggiorna stato locale
            self.function_states = loco_info['functions']
            active_funcs = [f"F{k}" for k, v in self.function_states.items() if v]
            if active_funcs:
                print(f" {OK} Active: {', '.join(active_funcs)}")
            else:
                print(f" {OK} No functions active")
        else:
            print(f" {WARN}  Cannot read state (using default: all OFF)")

    def _sync_state(self) -> bool:
        """
        Sincronizza stato da Z21 (polling periodico).
        Legge: velocità, direzione, funzioni, track power.

        Returns:
            True se qualcosa è cambiato (serve ridisegnare UI)
        """
        changed = False

        # 1. Sincronizza track power status
        status = self.z21.get_status()
        if status:
            old_power = self.track_power_on
            self.track_power_on = status['track_power_on']
            if old_power != self.track_power_on:
                changed = True
                # Suono feedback per cambi power da esterno (Z21 fisico o JMRI)
                if not self.track_power_on:
                    # Power OFF
                    subprocess.Popen(['afplay', '/System/Library/Sounds/Frog.aiff'],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    # Power ON
                    subprocess.Popen(['afplay', '/System/Library/Sounds/Funk.aiff'],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # 2. Sincronizza stato locomotiva (solo se power on e dopo cooldown)
        # Aspetta command_cooldown secondi dopo l'ultimo comando per evitare conflitti con JMRI
        time_since_command = time.time() - self.last_command_time

        if self.track_power_on and time_since_command >= self.command_cooldown:
            # Determina quale address interrogare (come in _sync_function_states)
            if "CONSIST" in self.all_addresses.get(self.address, ""):
                consist_locos = self.consists.get(self.address, [])
                query_address = None
                for loco in consist_locos:
                    if loco['role'].lower() == 'lead':
                        query_address = loco['address']
                        break
                if not query_address:
                    return changed
            else:
                query_address = self.address

            loco_info = self.z21.get_loco_info(query_address)
            if loco_info:
                # Controlla cambiamenti velocità/direzione (solo se abilitato)
                if self.sync_movement:
                    if loco_info['speed'] != self.speed or loco_info['forward'] != self.forward:
                        self.speed = loco_info['speed']
                        self.forward = loco_info['forward']
                        changed = True

                # Controlla cambiamenti funzioni (sempre sincronizzato)
                if 'functions' in loco_info:
                    if loco_info['functions'] != self.function_states:
                        self.function_states = loco_info['functions']
                        changed = True

        return changed

    def increase_speed(self, amount: int = 5):
        """Aumenta velocità."""
        self.speed = min(self.speed + amount, self.max_speed)
        self.send_speed()

    def decrease_speed(self, amount: int = 5):
        """Diminuisci velocità."""
        self.speed = max(self.speed - amount, 0)
        self.send_speed()

    def set_speed_percent(self, percent: int):
        """Imposta velocità percentuale (0-100)."""
        self.speed = round((percent / 100) * self.max_speed)
        self.send_speed()

    def emergency_stop(self):
        """Stop immediato."""
        self.speed = 0
        self.send_speed()

    def toggle_direction(self):
        """Cambia direzione."""
        self.forward = not self.forward
        self.send_speed()

    def send_speed(self):
        """Invia comando velocità alla Z21."""
        if self.is_virtual_consist:
            # Virtual Mode: control lead + rear separately
            # Send SAME direction to both - decoder CV29 handles physical reversal
            self.z21.set_loco_speed(self.lead_address, self.speed, self.forward)
            self.z21.set_loco_speed(self.rear_address, self.speed, self.forward)
        else:
            # DCC Mode or single loco: use consist/loco address
            self.z21.set_loco_speed(self.address, self.speed, self.forward)

        # Marca timestamp comando per evitare sync immediato (da tempo a JMRI di stabilizzarsi)
        self.last_command_time = time.time()
        self.show_status()

    def toggle_function(self, func_num: int):
        """Toggle una funzione ON/OFF."""
        # Determina address corretto
        if self.is_virtual_consist:
            # Virtual consist: use lead address for functions
            function_address = self.lead_address
            loco_data = self.locomotives.get(self.lead_address, {})
        elif "[IN CONSIST" in self.all_addresses.get(self.address, ""):
            function_address = self.address
            loco_data = self.locomotives.get(self.address, {})
        elif "CONSIST" in self.all_addresses.get(self.address, ""):
            # DCC Consist: usa lead address per funzioni normali
            consist_locos = self.consists.get(self.address, [])
            lead_address = None
            for loco in consist_locos:
                if loco['role'].lower() == 'lead':
                    lead_address = loco['address']
                    break
            if not lead_address:
                return  # Errore silenzioso
            function_address = lead_address
            loco_data = self.locomotives.get(lead_address, {})
        else:
            function_address = self.address
            loco_data = self.locomotives.get(self.address, {})

        functions = loco_data.get('functions', {})
        if func_num not in functions:
            return  # Funzione non definita

        func_data = functions[func_num]
        is_lockable = func_data.get('lockable', True)

        # F0 (luci) è speciale: se siamo in un consist, sincronizza su TUTTE le loco
        if func_num == 0 and (self.is_virtual_consist or "CONSIST" in self.all_addresses.get(self.address, "")):
            # Toggle stato
            current_state = self.function_states.get(func_num, False)
            new_state = not current_state
            self.function_states[func_num] = new_state

            if self.is_virtual_consist:
                # Virtual mode: control lead + rear
                loco_addresses = [self.lead_address, self.rear_address]
            else:
                # DCC mode: get all consist locos
                consist_locos = self.consists.get(self.address, [])
                loco_addresses = [loco['address'] for loco in consist_locos]

            for loco_addr in loco_addresses:
                # Leggi stato funzioni corrente della loco
                loco_func_states = {i: False for i in range(29)}
                loco_info = self.z21.get_loco_info(loco_addr)
                if loco_info and 'functions' in loco_info:
                    loco_func_states = loco_info['functions']

                # Aggiorna F0
                loco_func_states[0] = new_state

                # Invia comando a questa loco
                self.z21.set_loco_function(loco_addr, 0, new_state, loco_func_states)
        elif not is_lockable:
            # Funzione momentanea: ON per breve periodo poi OFF automatico
            self.function_states[func_num] = True
            self.z21.set_loco_function(function_address, func_num, True, self.function_states)
            self.show_status()  # Mostra verde
            time.sleep(0.8)  # Mantieni ON per 800ms
            self.function_states[func_num] = False
            self.z21.set_loco_function(function_address, func_num, False, self.function_states)
        else:
            # Funzione normale toggle (lockable): ON/OFF permanente
            current_state = self.function_states.get(func_num, False)
            new_state = not current_state
            self.function_states[func_num] = new_state
            self.z21.set_loco_function(function_address, func_num, new_state, self.function_states)

        # Marca timestamp comando per evitare sync immediato
        self.last_command_time = time.time()

        # Aggiorna display
        self.show_status()

    def list_locomotives(self):
        """List available locomotives."""
        print("\n\n" + "="*60)
        print("AVAILABLE LOCOMOTIVES AND CONSISTS")
        print("="*60)
        for addr, name in sorted(self.all_addresses.items()):
            current = " ← CURRENT" if addr == self.address else ""
            print(f"  {addr:2d} - {name}{current}")
        input("\nPress ENTER to continue...")

    def run(self):
        """Main controller loop."""
        print("\n" + "="*60)
        print(f"CONTROLLING: {self.all_addresses[self.address]}")
        print("="*60)

        # Loco dentro un consist: solo la modalità DCC le toglie il movimento
        consist_id = self.loco_consist.get(self.address)
        if consist_id:
            partner = next((l['address'] for l in self.consists[consist_id]
                            if l['address'] != self.address), None)
            if self.consist_modes.get(consist_id, True):
                print(f"\n{WARN}  Loco {self.address} belongs to virtual consist {consist_id}.")
                print(f"   It answers its own address, so it can be driven here alone;"
                      f" consist {consist_id} drives it together with {partner}.\n")
            else:
                print(f"\n{WARN}  Loco {self.address} belongs to DCC consist {consist_id} (CV19).")
                print(f"   Its speed answers only to consist address {consist_id};"
                      f" only functions reach it here.\n")
        else:
            print(f"\n{WARN}  IMPORTANT:")
            print("   - Locomotive must be on track")
            print("   - \\ = 0% | 1-9 = 10-90% | 0 = 100%")
            print("   - SPACE = gradual stop | TAB = EMERGENCY STOP toggle")
            print("   - Press 'h' for command help")
            print("   - Can coexist with JMRI (last command has priority)\n")

        input("Press ENTER to start control... ")

        # Sincronizza stato funzioni iniziale
        self._sync_function_states()

        # Pulisci schermo e mostra status completo
        self.show_status()

        # Salva impostazioni terminale
        old_settings = termios.tcgetattr(sys.stdin)

        try:
            # Metti terminale in modalità raw (cattura caratteri singoli)
            tty.setcbreak(sys.stdin.fileno())

            while self.running:
                # Controllo input non bloccante (timeout 0.1s)
                if select.select([sys.stdin], [], [], 0.1)[0]:
                    cmd = sys.stdin.read(1)  # NON lowercase - serve per Shift+lettere

                    # Prima controlla Shift+lettere (A-Z maiuscole)
                    if cmd.isupper() and 'A' <= cmd <= 'Z':
                        # Shift+A-Z = toggle F0-F25
                        func_num = ord(cmd) - ord('A')
                        self.toggle_function(func_num)
                    elif cmd == ',':
                        # , = toggle F26
                        self.toggle_function(26)
                    elif cmd == '.':
                        # . = toggle F27
                        self.toggle_function(27)
                    elif cmd == '-':
                        # - = toggle F28
                        self.toggle_function(28)
                    elif cmd.lower() == 'w':
                        self.increase_speed(5)
                    elif cmd.lower() == 's':
                        self.decrease_speed(5)
                    elif cmd == ' ':
                        self.emergency_stop()
                    elif cmd == '\\':
                        # Velocità 0 (stop immediato)
                        self.set_speed_percent(0)
                    elif cmd == '\t':
                        # Emergency stop toggle (TAB)
                        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                        if self.track_power_on:
                            # Suono emergency stop (interruttore che scatta)
                            subprocess.Popen(['afplay', '/System/Library/Sounds/Frog.aiff'],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            # Toglie corrente (emergenza immediata)
                            self.z21.track_power_off()
                            time.sleep(0.3)
                            # Ferma tutto
                            self.z21.emergency_stop_all()
                            time.sleep(0.1)
                            # Resetta velocità questa loco
                            self.speed = 0
                            self.send_speed()  # Uses virtual/DCC mode logic
                            self.track_power_on = False
                        else:
                            # Suono power on
                            subprocess.Popen(['afplay', '/System/Library/Sounds/Funk.aiff'],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            # Riaccende corrente
                            self.z21.track_power_on()
                            self.track_power_on = True
                        tty.setcbreak(sys.stdin.fileno())
                        self.show_status()
                    elif cmd == 'r':  # Shift+R resta F17
                        self.toggle_direction()
                    elif cmd == '0':
                        # Velocità 100%
                        self.set_speed_percent(100)
                    elif cmd in '123456789':
                        # Velocità 10-90%
                        percent = int(cmd) * 10
                        self.set_speed_percent(percent)
                    elif cmd.lower() == 'l':
                        # Ripristina terminale per input normale
                        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                        self.list_locomotives()
                        # Rimetti in modalità raw
                        tty.setcbreak(sys.stdin.fileno())
                        # Ridisegna display
                        self.show_status()
                    elif cmd.lower() == 'c':
                        # Ripristina terminale per input normale
                        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                        self.emergency_stop()
                        time.sleep(0.5)
                        self.select_locomotive()
                        self.speed = 0
                        self.forward = True
                        # Sync funzioni nuova loco
                        self._sync_function_states()
                        # Rimetti in modalità raw
                        tty.setcbreak(sys.stdin.fileno())
                        # Ridisegna display
                        self.show_status()
                    elif cmd.lower() == 'f':
                        # Sync funzioni: rilegge stato da locomotiva e aggiorna display
                        self._sync_function_states()
                        self.show_status()
                    elif cmd.lower() == 'h':
                        # Ripristina terminale per input normale
                        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                        self.show_help()
                        # Rimetti in modalità raw
                        tty.setcbreak(sys.stdin.fileno())
                        # Ridisegna display
                        self.show_status()
                    elif cmd.lower() == 'q':
                        print("\n\nExiting...")
                        self.emergency_stop()
                        time.sleep(0.5)
                        self.running = False

                # Polling periodico: sincronizza stato da Z21
                # (eseguito sempre ad ogni iterazione, non solo quando c'è input)
                now = time.time()
                if now - self.last_poll >= self.poll_interval:
                    if self._sync_state():
                        # Ridisegna UI solo se qualcosa è cambiato
                        self.show_status()
                    self.last_poll = now

        except KeyboardInterrupt:
            print("\n\n\033[91mCTRL+C detected - STOP!\033[0m")
        finally:
            # Restore terminal settings
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
            # Make sure to stop loco
            self.emergency_stop()
            time.sleep(0.3)
            self.z21.close()
            print(f"\n\n{OK} Controller closed. Locomotive stopped.\n")


def main():
    """Entry point."""
    address = None
    if len(sys.argv) > 1:
        try:
            address = int(sys.argv[1])
        except ValueError:
            print(f"{ERR} Invalid address: {sys.argv[1]}")
            sys.exit(1)

    controller = LocoController(address)
    controller.run()


if __name__ == '__main__':
    main()
