# Linux Mint Workstation — SSH Setup & Quick Guide

## Step 1: Run on the Linux Mint PC (one-time setup)

Open a terminal on the Linux Mint PC and run:

```bash
sudo apt update && sudo apt install -y openssh-server avahi-daemon tmux git htop curl
sudo systemctl enable --now ssh avahi-daemon
sudo ufw allow 22/tcp 2>/dev/null || true
```

Then grab its **username, LAN IP, and hardware specs** (paste the output back to me so we know what it can run):

```bash
echo "USER: $(whoami)"
echo "HOST: $(hostname).local"
echo "IP:   $(hostname -I | awk '{print $1}')"
echo "CPU:  $(lscpu | grep 'Model name' | sed 's/.*:\s*//') ($(nproc) threads)"
echo "RAM:  $(free -h | awk '/Mem:/ {print $2}')"
echo "DISK:" && df -h / | tail -n 1
echo "GPU:"  && lspci | grep -iE 'vga|3d|display'
```

*(Optional — keep it awake while plugged in so SSH doesn't drop on idle):*

```bash
sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
```

---

## Step 2: Run on THIS Laptop (passwordless SSH)

Replace `<mint_user>` and `<mint_ip>` with the values printed in Step 1:

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub <mint_user>@<mint_ip>
ssh <mint_user>@<mint_ip> "echo 'SSH OK on' \$(hostname)"
```

Add a clean shortcut so you can just type `ssh mint`:

```bash
cat >> ~/.ssh/config <<'EOF'

Host mint
    HostName <mint_ip>
    User <mint_user>
    IdentityFile ~/.ssh/id_ed25519
    ServerAliveInterval 30
EOF
```

---

## Ideas Once Connected (Tailored to Your Stack)

- **Offload Heavy Builds:** Compile Flutter APKs, Blender renders (`NUST Technovation`), or Docker stacks without heating up your main laptop.
- **Dedicated AI / Media Worker:** Run local Ollama models, Faster-Whisper STT, or background video/model processing for Wakina & mRead.
- **Always-On Home Lab / Mirror:** Act as a secondary backup mirror for `gnresearch`, `Wakina Write`, `MSpot`, and `iLearn` — or run background downloaders / cron automations.
- **Robotics & Dev Sandbox:** Run ROS2/Gazebo simulations, test servers, or Linux networking experiments cleanly in isolation.
