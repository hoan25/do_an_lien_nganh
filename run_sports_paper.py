"""
Run Sports training after Beauty is done.
Execute this script manually when Beauty finishes, or let it run:
  python run_sports_paper.py
"""
import subprocess
import sys

PYTHON = r"C:\Users\20146\AppData\Local\Programs\Python\Python313\python.exe"

cmd = [
    PYTHON, "run_icsr.py",
    "--dataset", "sports",
    "--epochs", "100",
    "--steps_per_epoch", "500",
    "--eval_steps", "2000",
    "--test_every", "10",
    "--device", "cpu",
    "--output_dir", "output_sports_paper",
]

print(f"Starting Sports full training (100 epochs x 500 steps)...")
print(f"Command: {' '.join(cmd)}")
result = subprocess.run(cmd, cwd=r"d:\đồ án liên ngành\Submodularity-aided-Reinforcement-Learning-SRS-main\Submodularity-aided-Reinforcement-Learning-SRS-main")
sys.exit(result.returncode)
