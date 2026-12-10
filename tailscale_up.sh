# 1. Reset existing funnel configs (if needed)
sudo tailscale funnel off

# 2. Route WebSocket event stream, uploads and health check to Backend (8000)
sudo tailscale serve --bg --set-path /_event http://127.0.0.1:8000/_event
sudo tailscale serve --bg --set-path /_upload http://127.0.0.1:8000/_upload
sudo tailscale serve --bg --set-path /ping http://127.0.0.1:8000/ping

# 3. Proxy main web traffic to Frontend (3000) and make it public.
# Must come last: each `tailscale serve` call above turns the Funnel off
sudo tailscale funnel --bg 3000
