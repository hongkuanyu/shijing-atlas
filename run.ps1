param([int]$Port = 8501)

$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
python -m streamlit run "$PSScriptRoot\main.py" --server.port $Port