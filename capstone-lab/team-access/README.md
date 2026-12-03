# Team access

Read `Capstone Database Access Guide.pdf`. This package contains no private keys or passwords.

1. On your own computer, create a key with `ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\capstone-team"`. Use a different filename if that key already exists.
2. Give the project owner only the `.pub` line. Keep your private key on your computer. The owner enrolls it with `enroll_team_key.py` and supplies only the database credentials you need.
3. Open PowerShell in this folder and run `& '.\Connect-Team.ps1' -IdentityFile "$env:USERPROFILE\.ssh\capstone-team"`. Leave the terminal open.
4. In a second terminal here, create a virtual environment with `python -m venv .venv`, install clients with `& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt`, then run `& '.\.venv\Scripts\python.exe' '.\read_samples.py'`. Type the MongoDB and Redis reader passwords separately when prompted.

The free relay lasts 60 minutes. Its host and port change when restarted; obtain a fresh `endpoint.json` from the owner. An SSH shell or SFTP request being rejected is expected: this account permits database forwarding only. Close the tunnel with Ctrl+C. Never accept an unexpected host-key change.

The owner can use the already authorized local test identity at `F:\Capstone-DMZ-Lab\private\relay-owner-ed25519`. Do not distribute that private key or the owner's complete credential file.
