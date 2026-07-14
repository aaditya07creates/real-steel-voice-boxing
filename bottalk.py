"""
Real Steel Voice Boxing Controller - ADVANCED COMBO SYSTEM
Supports stance modifiers and hold mechanics for realistic boxing
"""

import json
import queue
import sys
import sounddevice as sd
import vosk
import pydirectinput
import time
from collections import deque
import threading

# Configuration
SAMPLE_RATE = 16000
BLOCK_SIZE = 4000

# Base commands (without modifiers)
BASE_COMMANDS = {
    'right': 'i',         # Right jab (changed from 'jab')
    'left': 'j',          # Left jab
    'upper': 'l',         # Right uppercut (changed from 'uppercut')
    'hook': 'k',          # Left hook
    'block': 'f',
    'guard': 'f',
    'back': 'a',
    'forward': 'w'
}

# Modifier keywords - SINGLE WORDS ONLY
MODIFIERS = {
    'heavy': 'd',         # Hold D before punch for heavy variant
    'body': 's',          # Hold S before punch for body variant
}

# Special combo sequences
COMBO_SEQUENCES = {
    'fire': [
        ('body', 'left'),      # Body left
        ('body', 'right'),     # Body right
        (None, 'left'),        # Normal left
        ('heavy', 'upper')     # Heavy upper
    ],
    'destroyer': [
        ('heavy', 'right'),    # Heavy right to start
        ('heavy', 'left'),     # Heavy left hook
        (None, 'upper'),       # Quick uppercut
        ('heavy', 'hook'),     # Heavy hook
        ('heavy', 'upper')     # Finishing heavy uppercut
    ]
}

class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    BOLD = '\033[1m'
    END = '\033[0m'

class VoiceBoxingController:
    def __init__(self):
        print(f"\n{Colors.BOLD}{Colors.CYAN}=== REAL STEEL VOICE BOXING CONTROLLER ==={Colors.END}")
        print(f"{Colors.CYAN}Advanced Combo System with Stance Modifiers{Colors.END}\n")

        # Load Vosk model
        print(f"{Colors.YELLOW}Initializing Vosk speech recognition...{Colors.END}")

        try:
            model = vosk.Model(lang="en-us")
        except:
            print(f"{Colors.RED}Error: Could not load Vosk model{Colors.END}")
            sys.exit(1)

        self.recognizer = vosk.KaldiRecognizer(model, SAMPLE_RATE)
        self.recognizer.SetWords(True)
        self.recognizer.SetMaxAlternatives(0)
        self.recognizer.SetPartialWords(True)  # Enable partial words for faster response

        self.audio_queue = queue.Queue()
        self.running = False

        # Stats and tracking
        self.commands_executed = 0
        self.last_command_time = 0
        self.response_times = deque(maxlen=10)
        self.start_time = None
        self.executed_commands = {}  # Track individual commands with timestamps
        self.last_partial = ""
        self.current_phrase_words = []  # Track words in current phrase

        # Block state tracking
        self.block_thread = None
        self.blocking = False

        print(f"{Colors.GREEN}✓ Voice recognition ready!{Colors.END}\n")

    def audio_callback(self, indata, frames, time_info, status):
        """Called by sounddevice for each audio block"""
        if status:
            print(f"{Colors.RED}Audio status: {status}{Colors.END}")
        self.audio_queue.put(bytes(indata))

    def hold_block(self):
        """Hold block button for exactly 2 seconds"""
        self.blocking = True
        pydirectinput.keyDown('f')
        print(f"{Colors.CYAN}[BLOCKING...]{Colors.END}")
        time.sleep(2.0)  # Hold for exactly 2 seconds
        pydirectinput.keyUp('f')
        self.blocking = False
        print(f"{Colors.CYAN}[BLOCK RELEASED]{Colors.END}")

    def execute_combo_sequence(self, combo_name):
        """Execute a named combo sequence"""
        sequence = COMBO_SEQUENCES.get(combo_name)
        if not sequence:
            return

        combo_display = combo_name.upper()
        num_moves = len(sequence)

        print(f"\n{Colors.BOLD}{Colors.MAGENTA}🔥 {combo_display} COMBO ACTIVATED! 🔥{Colors.END}")

        for i, (modifier, punch) in enumerate(sequence, 1):
            base_key = BASE_COMMANDS[punch]

            if modifier:
                modifier_key = MODIFIERS[modifier]
                modifier_name = modifier.upper()
                punch_name = punch.upper()

                print(f"{Colors.MAGENTA}  [{i}/{num_moves}] {modifier_name} {punch_name} → {modifier_key.upper()}+{base_key.upper()}{Colors.END}")

                pydirectinput.keyDown(modifier_key)
                time.sleep(0.05)
                pydirectinput.press(base_key)
                time.sleep(0.05)
                pydirectinput.keyUp(modifier_key)
            else:
                punch_name = punch.upper()
                print(f"{Colors.GREEN}  [{i}/{num_moves}] {punch_name} → {base_key.upper()}{Colors.END}")
                pydirectinput.press(base_key)

            # Delay between moves
            time.sleep(0.15)

        print(f"{Colors.BOLD}{Colors.MAGENTA}🔥 {combo_display} COMPLETE! 🔥{Colors.END}\n")

    def execute_combo(self, modifier, base_key, word_combo):
        """Execute a combo with modifier + base key"""
        if modifier:
            # Hold modifier, press base, release modifier
            pydirectinput.keyDown(modifier)
            time.sleep(0.05)  # Small delay for game to register
            pydirectinput.press(base_key)
            time.sleep(0.05)
            pydirectinput.keyUp(modifier)

            modifier_name = "HEAVY" if modifier == 'd' else "BODY"
            print(f"{Colors.MAGENTA}[✓ COMBO] '{word_combo}' → {modifier.upper()}+{base_key.upper()} ({modifier_name}){Colors.END}")
        else:
            # Just press base key
            pydirectinput.press(base_key)
            print(f"{Colors.GREEN}[✓] '{word_combo}' → {base_key.upper()}{Colors.END}")

    def process_result(self, text, is_final=False):
        """Process recognized text and execute command with modifiers"""
        words = text.lower().split()

        if not words:
            return

        current_time = time.time()

        # Clean up old entries (older than 0.5 seconds for faster re-triggering)
        self.executed_commands = {
            cmd: timestamp
            for cmd, timestamp in self.executed_commands.items()
            if current_time - timestamp < 0.5
        }

        # If this is a final result, reset current phrase tracking
        if is_final:
            self.current_phrase_words = []

        # Check for FIRE COMBO
        if 'fire' in words or ('fire' in ' '.join(words) and 'combo' in ' '.join(words)):
            combo_key = 'fire_combo'
            if combo_key not in self.executed_commands:
                self.executed_commands[combo_key] = current_time
                self.commands_executed += 1

                combo_thread = threading.Thread(target=self.execute_combo_sequence, args=('fire',), daemon=True)
                combo_thread.start()
            return

        # Check for DESTROYER COMBO
        if 'destroyer' in words:
            combo_key = 'destroyer_combo'
            if combo_key not in self.executed_commands:
                self.executed_commands[combo_key] = current_time
                self.commands_executed += 1

                combo_thread = threading.Thread(target=self.execute_combo_sequence, args=('destroyer',), daemon=True)
                combo_thread.start()
            return

        # Process each word individually for fast response
        for word in words:
            # Skip if this word was already processed in current phrase
            if word in self.current_phrase_words:
                continue

            # Check for modifiers
            modifier = None
            if word in MODIFIERS:
                modifier = MODIFIERS[word]
                continue  # Wait for next word to be the punch

            # Check for base commands
            if word in BASE_COMMANDS:
                base_command = BASE_COMMANDS[word]

                # Create unique command key
                if modifier:
                    cmd_key = f"{modifier}+{base_command}"
                else:
                    cmd_key = base_command

                # Check if this exact command was just executed
                if cmd_key in self.executed_commands:
                    time_since = current_time - self.executed_commands[cmd_key]
                    if time_since < 0.3:  # Reduced from 0.5 to 0.3 for faster response
                        continue

                # Mark word as processed in current phrase
                self.current_phrase_words.append(word)

                # Special case: BLOCK
                if base_command == 'f' and not self.blocking:
                    self.executed_commands[cmd_key] = current_time
                    self.commands_executed += 1

                    if self.block_thread and self.block_thread.is_alive():
                        continue
                    self.block_thread = threading.Thread(target=self.hold_block, daemon=True)
                    self.block_thread.start()
                    continue

                # Execute the command
                self.executed_commands[cmd_key] = current_time
                self.commands_executed += 1
                self.execute_combo(modifier, base_command, word.upper())

                # Reset modifier after use
                modifier = None

    def start(self):
        """Start the voice controller"""
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.GREEN}🎤 LISTENING FOR COMMANDS{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.END}\n")

        print(f"{Colors.CYAN}Base Punches (Single Words):{Colors.END}")
        print(f"  {Colors.BOLD}RIGHT{Colors.END} → I (right punch)")
        print(f"  {Colors.BOLD}LEFT{Colors.END} → J (left punch)")
        print(f"  {Colors.BOLD}UPPER{Colors.END} → L (uppercut)")
        print(f"  {Colors.BOLD}HOOK{Colors.END} → K (left hook)")

        print(f"\n{Colors.MAGENTA}Combo Punches (Two Words):{Colors.END}")
        print(f"  {Colors.BOLD}HEAVY RIGHT{Colors.END} → D+I (heavy right)")
        print(f"  {Colors.BOLD}HEAVY LEFT{Colors.END} → D+J (heavy left)")
        print(f"  {Colors.BOLD}HEAVY UPPER{Colors.END} → D+L (heavy uppercut)")
        print(f"  {Colors.BOLD}HEAVY HOOK{Colors.END} → D+K (heavy hook)")
        print(f"  {Colors.BOLD}BODY RIGHT{Colors.END} → S+I (body right)")
        print(f"  {Colors.BOLD}BODY LEFT{Colors.END} → S+J (body left)")
        print(f"  {Colors.BOLD}BODY UPPER{Colors.END} → S+L (body uppercut)")
        print(f"  {Colors.BOLD}BODY HOOK{Colors.END} → S+K (body hook)")

        print(f"\n{Colors.CYAN}Defense & Movement:{Colors.END}")
        print(f"  {Colors.BOLD}BLOCK{Colors.END} → F (hold 2 seconds)")
        print(f"  {Colors.BOLD}BACK{Colors.END} → A")
        print(f"  {Colors.BOLD}FORWARD{Colors.END} → W")

        print(f"\n{Colors.BOLD}{Colors.MAGENTA}🔥 SPECIAL COMBOS:{Colors.END}")

        print(f"\n  {Colors.BOLD}FIRE COMBO{Colors.END} (4-hit speed combo):")
        print(f"    1. BODY LEFT → S+J")
        print(f"    2. BODY RIGHT → S+I")
        print(f"    3. LEFT → J")
        print(f"    4. HEAVY UPPER → D+L")

        print(f"\n  {Colors.BOLD}DESTROYER{Colors.END} (5-hit devastation):")
        print(f"    1. HEAVY RIGHT → D+I")
        print(f"    2. HEAVY LEFT → D+J")
        print(f"    3. UPPER → L")
        print(f"    4. HEAVY HOOK → D+K")
        print(f"    5. HEAVY UPPER → D+L")

        print(f"\n{Colors.YELLOW}💡 All single-word commands for speed!{Colors.END}")
        print(f"{Colors.YELLOW}   Say: 'RIGHT LEFT UPPER HOOK'{Colors.END}")
        print(f"{Colors.YELLOW}   Or: 'HEAVY RIGHT' 'BODY UPPER'{Colors.END}")
        print(f"{Colors.YELLOW}   Or: 'FIRE COMBO' or 'DESTROYER'!{Colors.END}")
        print(f"{Colors.YELLOW}Press Ctrl+C to stop{Colors.END}\n")

        self.running = True
        self.start_time = time.time()

        try:
            with sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                dtype='int16',
                channels=1,
                callback=self.audio_callback
            ):
                print(f"{Colors.GREEN}🎤 Ready! Start speaking...{Colors.END}\n")

                while self.running:
                    data = self.audio_queue.get()

                    if self.recognizer.AcceptWaveform(data):
                        # Final result - phrase complete
                        result = json.loads(self.recognizer.Result())
                        if 'text' in result and result['text']:
                            self.process_result(result['text'], is_final=True)
                            self.last_partial = ""
                    else:
                        # Partial result - process immediately for speed
                        partial = json.loads(self.recognizer.PartialResult())
                        if 'partial' in partial and partial['partial']:
                            current_partial = partial['partial']

                            # Only process if partial actually changed
                            if current_partial != self.last_partial:
                                # Check if new words were added
                                old_words = set(self.last_partial.split())
                                new_words = set(current_partial.split())

                                # Process if there are actually new words
                                if new_words - old_words or not old_words:
                                    self.last_partial = current_partial
                                    self.process_result(current_partial, is_final=False)

        except KeyboardInterrupt:
            self.stop()
        except Exception as e:
            print(f"\n{Colors.RED}Error: {e}{Colors.END}")
            self.stop()

    def stop(self):
        """Stop the voice controller"""
        self.running = False

        # Release any held keys
        if self.blocking:
            pydirectinput.keyUp('f')

        if self.start_time:
            runtime = time.time() - self.start_time

            print(f"\n{Colors.CYAN}{'='*70}{Colors.END}")
            print(f"{Colors.GREEN}Voice Controller Stopped{Colors.END}")
            print(f"  Runtime: {runtime:.1f}s")
            print(f"  Commands executed: {self.commands_executed}")

            if runtime > 0:
                cpm = (self.commands_executed / runtime) * 60
                print(f"  Commands per minute: {cpm:.1f}")

            print(f"{Colors.CYAN}{'='*70}{Colors.END}\n")

def main():
    """Main entry point"""
    controller = VoiceBoxingController()
    controller.start()

if __name__ == "__main__":
    main()