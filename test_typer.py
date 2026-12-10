#!/usr/bin/env python3
"""
Test script for Auto Typer by Cirwilius core functionality
"""

from auto_typer import AutoTyperCore
import time

def test_core():
    print("Testing Auto Typer by Cirwilius - Core...")
    
    core = AutoTyperCore()
    
    # Add test entries
    core.add_entry("Hola mundo\n", delay=0.01, variation=0.005, repeat=2)
    core.add_entry("Segunda entrada", delay=0.01, variation=0.005, repeat=1)
    core.add_entry("Tercera linea\tcon tab", delay=0.01, variation=0.005, repeat=1)
    
    core.global_delay = 0.01
    core.global_delay_variation = 0.005
    core.entry_delay = 0.1
    core.repeat_count = 2
    core.typing_method = "sendkeys"
    
    finished = {"value": False}
    
    def on_finished():
        finished["value"] = True
        print("\n[OK] Typing finished!")
        
    core.on_typing_finished = on_finished
    
    print("Starting typing in 3 seconds... (switch to a text editor)")
    time.sleep(3)
    
    print("Typing started!")
    core.start()
    
    # Wait for completion
    while not finished["value"] and core.running:
        time.sleep(0.1)
        if core.current_entry_index < len(core.entries):
            entry = core.entries[core.current_entry_index]
            print(f"  Entry {core.current_entry_index + 1}/{len(core.entries)}: '{entry['text'][:30]}...' (repeat {core.current_repeat + 1})")
    
    print("Test completed!")

if __name__ == "__main__":
    test_core()