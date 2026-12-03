"""Create the shareable PDF and client kit using bundled document dependencies."""
from datetime import datetime
import json
from pathlib import Path
import shutil
from xml.sax.saxutils import escape
import zipfile

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted

HERE=Path(__file__).parent
KIT=HERE/'team-access'
OUT=HERE/'output'/'pdf'
OUT.mkdir(parents=True,exist_ok=True)
status=json.loads((HERE/'relay-status.json').read_text(encoding='utf-8-sig'))
checks=json.loads((HERE/'simulator-results.json').read_text())
if status.get('status')!='running' or not status.get('public_circuit_verified') or checks['error'] is not None or checks.get('access_path')!='capstone-team-public':
    raise SystemExit('Create the active-access guide only after the public circuit verifies successfully')
private=Path(r'F:\Capstone-DMZ-Lab\private')
key=next(line for line in (private/'known_hosts').read_text().splitlines() if line.startswith('capstone-firewall ssh-ed25519 '))
(KIT/'known_hosts').write_text(key+'\n')
endpoint={key:status[key] for key in ['host','port','username','expected_expiry_ist']}
(KIT/'endpoint.json').write_text(json.dumps(endpoint,indent=2))
expiry=datetime.fromisoformat(status['expected_expiry_ist']).strftime('%d %B %Y at %I:%M %p IST')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='GuideTitle',fontName='Helvetica-Bold',fontSize=23,leading=27,textColor=colors.black,spaceAfter=12))
styles.add(ParagraphStyle(name='SectionTitle',fontName='Helvetica-Bold',fontSize=15,leading=19,textColor=colors.black,spaceBefore=10,spaceAfter=8,keepWithNext=True))
styles.add(ParagraphStyle(name='StepTitle',fontName='Helvetica-Bold',fontSize=11,leading=14,textColor=colors.black,spaceBefore=9,spaceAfter=4,keepWithNext=True))
styles.add(ParagraphStyle(name='GuideBody',fontName='Helvetica',fontSize=10.3,leading=14,spaceAfter=7))
styles.add(ParagraphStyle(name='SmallGuide',fontName='Helvetica',fontSize=9,leading=12,spaceAfter=6))
styles.add(ParagraphStyle(name='GuideCode',fontName='Courier',fontSize=8.6,leading=11,spaceBefore=4,spaceAfter=8,leftIndent=7))
story=[]
def p(text,style='GuideBody'):
    story.append(Paragraph(text,styles[style]))
def code(text):
    if any(len(line)>93 for line in text.splitlines()):
        raise ValueError('Command line too long for document')
    story.append(Preformatted(text,styles['GuideCode']))
def heading(text):
    p(text,'SectionTitle')
def step(text):
    p(text,'StepTitle')

p('Capstone database access guide','GuideTitle')
p('Connect to the fictional MongoDB and Redis protocol simulators through a temporary, key-authenticated SSH relay. No VPN or home-router port forwarding is required. Your database client connects to a local loopback port while SSH carries traffic to the isolated lab.')
p('<b>Access requires two approvals:</b> the project owner must enroll your SSH public key and separately provide the appropriate simulator password. No private keys or passwords are included in this guide or the client package.')
rows=[['Session detail','Current value'],['Public relay endpoint',status['endpoint']],['SSH user','capstone-team'],['Expected free-session expiry',expiry],['Redis client endpoint','127.0.0.1:16379'],['MongoDB client endpoint','127.0.0.1:27018']]
header_style=ParagraphStyle('TableHead',parent=styles['SmallGuide'],textColor=colors.white,fontName='Helvetica-Bold')
table=Table([[Paragraph(escape(value),header_style if index==0 else styles['SmallGuide']) for value in row] for index,row in enumerate(rows)],colWidths=[5.2*cm,11.2*cm],hAlign='LEFT')
table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.5,colors.HexColor('#D9D9D9')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F2F5F8')])]))
story.append(table);story.append(Spacer(1,9))
p('The endpoint changes when the relay restarts. Use the newest endpoint.json from the owner. The free session lasts about 60 minutes; the computer and both active lab VMs must stay on and connected. This endpoint belongs to the relay service, not the home router.')
heading('Quick start on the owner computer')
p('Open PowerShell in the extracted team-access folder. Your existing authorized owner test key is already enrolled. Keep the first terminal open:')
code("& '.\\Connect-Team.ps1' `\n  -IdentityFile 'F:\\Capstone-DMZ-Lab\\private\\relay-owner-ed25519'")
p('In a second terminal, the existing local sample client can load your private credentials automatically:')
code("python 'C:\\Users\\Nitti\\OneDrive - SSN Trust\\Offcourse\\capstone-lab\\sample_clients.py'")
p('Do not distribute the owner test private key or the complete private credential file. For another person, follow the next page.','SmallGuide')

story.append(PageBreak())
heading('Access for a teammate')
step('1 Create your SSH key on your own computer')
p('Windows requires OpenSSH Client and Python. Use a new key filename if the one below already exists. Choose a passphrase when prompted; never send the private key to anyone.')
code('ssh-keygen -t ed25519 -f "$env:USERPROFILE\\.ssh\\capstone-team"\nGet-Content "$env:USERPROFILE\\.ssh\\capstone-team.pub"')
p('Send only the public-key line beginning with ssh-ed25519 to the project owner. Wait for enrollment. The owner cannot safely generate a personal private key on your behalf.')
step('2 Receive the client package and reader passwords')
p('Extract Capstone Team Access.zip into a folder. It contains Connect-Team.ps1, read_samples.py, requirements.txt, a pinned known_hosts file, the current endpoint.json, and this guide. Obtain the MongoDB and Redis project_reader passwords separately from the owner; the two passwords differ.')
step('3 Open the SSH tunnel')
p('Open PowerShell in that folder and run:')
code("& '.\\Connect-Team.ps1' `\n  -IdentityFile \"$env:USERPROFILE\\.ssh\\capstone-team\"")
p('If requested, enter your private-key passphrase. Keep the terminal open. A shell or SFTP request being rejected is expected: this account permits database forwarding only. Do not accept unexpected SSH host-key changes.')
step('4 Install the client libraries and read the samples')
p('In a second PowerShell terminal in the same folder, use Python 3.12 or another version supported by the pinned clients:')
code("python -m venv .venv\n& '.\\.venv\\Scripts\\python.exe' -m pip install -r requirements.txt\n& '.\\.venv\\Scripts\\python.exe' '.\\read_samples.py'")
p('Enter each database password at its prompt; input is hidden and is not saved. Expected output includes three fictional student records, Redis PING True, and the Redis value synthetic lab data. Reader accounts cannot change records.')

story.append(PageBreak())
heading('Scope and operator controls')
p('MongoDB access is limited to capstone.records, with equality queries and a small supported write subset for writer accounts. Redis access is limited to database 0 and keys beginning with capstone:. These are protocol simulators, not production database engines. Aggregation, arbitrary query operators, scripting, modules, server administration, and other unsupported features return errors.')
p('Both SSH and database authentication are required. The public relay targets only the separate SSH listener on private port 2222. It does not publish administrative SSH, MongoDB port 27017, Redis port 6379, or the protected subnet. Database traffic is encrypted through the public relay to the firewall; the final hop uses the isolated virtual network.')
step('Enroll a public key as the owner')
p('Run this from the capstone-lab folder after receiving and saving the teammate public key. Never use a private-key file here:')
code("python '.\\enroll_team_key.py' 'C:\\path\\to\\teammate.pub'")
p('Only the owner test key is currently enrolled. Each teammate must complete enrollment before using the guide. Provide reader credentials by default; provide writer credentials only when that person needs to modify fictional data.')
step('Stop or renew the public relay')
code("python '.\\pinggy_relay.py' status\npython '.\\pinggy_relay.py' stop\n& '.\\Start-Pinggy.ps1'")
p('Stopping the relay leaves the local services running. Start-Pinggy.ps1 creates a new session, verifies access, and refreshes the guide and client package. Share the refreshed files because the address changes. There is no automatic reconnect, paid upgrade, or permanent public endpoint.')
step('Troubleshooting')
for text in [
    '<b>Connection timed out:</b> confirm the free session has not expired, obtain the latest endpoint.json, and check the owner computer and VMs are awake.',
    '<b>Permission denied publickey:</b> confirm your exact public key was enrolled and Connect-Team.ps1 points to your matching private key.',
    '<b>Address already in use:</b> close an older local tunnel before opening another on ports 16379 and 27018.',
    '<b>Database authentication failed:</b> use the engine-specific reader password. MongoDB uses authSource capstone and SCRAM-SHA-256; Redis uses RESP2.',
    '<b>Disconnect:</b> press Ctrl+C in the tunnel terminal. Never disable a firewall to fix a connection.'
]:
    p(text,'SmallGuide')
step('Verification and limits')
p('The restricted listener passed 10 shell, forwarding, key and privilege checks. The public circuit passed all 55 simulator and security checks from the owner computer. Automatic startup and data persistence after a full DMZ reboot were also verified. A separate teammate on an independent network still needs to complete their own access test.','SmallGuide')
p('Provider reference: https://pinggy.io/docs/tcp_tunnels/ and https://pinggy.io/help/','SmallGuide')

target=OUT/'Capstone Database Access Guide.pdf'
def footer(canvas,doc):
    canvas.saveState();canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#555555'))
    canvas.drawString(2.2*cm,1.1*cm,'Capstone access guide  |  12 November 2026')
    canvas.drawRightString(A4[0]-2.2*cm,1.1*cm,str(doc.page));canvas.restoreState()
doc=SimpleDocTemplate(str(target),pagesize=A4,rightMargin=2.2*cm,leftMargin=2.2*cm,topMargin=1.7*cm,bottomMargin=1.7*cm,title='Capstone database access guide',author='Capstone project team')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
shutil.copy2(target,KIT/target.name)
archive=HERE/'Capstone Team Access.zip'
allowed=['Connect-Team.ps1','read_samples.py','requirements.txt','known_hosts','endpoint.json','README.md',target.name]
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as package:
    for name in allowed:
        package.write(KIT/name,arcname=name)
print('Created access guide: '+str(target))
print('Created client package without secrets: '+str(archive))
