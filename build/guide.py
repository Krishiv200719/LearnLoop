"""Prints build/guide.html to 'LearnLoop Study Guide.pdf' with Chrome."""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(ROOT, "LearnLoop Study Guide.pdf")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={OUT}", "file://" + os.path.join(HERE, "guide.html")], capture_output=True)
print("saved", OUT)
