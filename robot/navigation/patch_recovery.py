import re, sys

p = "robot/navigation/line_follower.py"
s = open(p, encoding="utf-8").read()

if "LineRecovery" in s:
    sys.exit("Ja esta aplicado (LineRecovery ja existe no line_follower.py).")

def sub(pattern, repl, what):
    global s
    new, n = re.subn(pattern, repl, s, count=1, flags=re.M)
    if n != 1:
        sys.exit(f"ERRO: nao encontrei o sitio para: {what}. Nada foi alterado.")
    s = new

# 1) import
sub(r"^(from robot\.navigation\.motors import open_motors\n)",
    r"\1from robot.navigation.recovery import LineRecovery\n",
    "import do LineRecovery")

# 2) criar o objeto antes do ciclo
sub(r"^(    drive\(0, 0\)\n\s*\n    try:)",
    r"    recovery = LineRecovery()\n\n\1",
    "criar recovery antes do ciclo")

# 3) ramo 'ligne perdue': em vez de parar, usar a recuperacao
sub(r"^( *)# Arr.t de s.curit. si la ligne est perdue\n", 
    r"\1# Ligne perdue : maintien, puis recherche, puis arrêt de sécurité\n",
    "comentario do ramo ligne perdue")
sub(r"(if error is None:\n)[ ]*drive\(0, 0\)\n[ ]*\n", r"\1",
    "remover o drive(0, 0) do ramo ligne perdue")
sub(r'^( *)status = "LIGNE PERDUE - STOP"\n',
    r"\1left_speed, right_speed, status = recovery.step(time.monotonic())\n"
    r"\1drive(left_speed, right_speed)\n",
    "ligne perdue -> recovery.step")

# 4) avisar a recuperacao quando a linha e vista
sub(r"^( *# Commande des moteurs\n *drive\(left_speed, right_speed\)\n)",
    r"\1                recovery.line_seen(filtered_error, left_speed, right_speed)\n",
    "recovery.line_seen")

open(p, "w", encoding="utf-8").write(s)
print("OK: line_follower.py atualizado.")
