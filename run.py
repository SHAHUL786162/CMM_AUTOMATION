"""
run.py

Simple launcher script to start the full CMM automation app.
This is used for:
- Laptop demo
- Raspberry Pi deployment
- Debugging

It simply imports and runs app/main.py
"""

import sys

# Force Python to import from the app/ directory
import app.main

if __name__ == "__main__":
    try:
        app.main.main()
    except Exception as e:
        print("\n[CRITICAL ERROR] Application crashed:")
        print(e)
        print("\nCheck logs/app.log for details.\n")
        sys.exit(1)

