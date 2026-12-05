#!/bin/bash
# Round 2 continuation after fixes: A2 with :latest tag, then Flint (download resumed with aria2c), then report.
cd /Users/2402525/work/aiBenchmark/llm-coding-bench
export DOCKER_CONFIG=/private/tmp/claude-502/s/234580446633/scratchpad/dockercfg DOCKER_HOST=unix://$HOME/.docker/run/docker.sock
S=/private/tmp/claude-502/s/234580446633/scratchpad
SSH=(ssh -i $S/podkey -o UserKnownHostsFile=$S/known_hosts -o ServerAliveInterval=30 -o ConnectTimeout=20 root@213.192.2.109 -p 40078)
log() { echo "[$(date +%H:%M:%S)] $*" >> pipeline.log; }
tunnel() {
  curl -s -m 10 http://127.0.0.1:18434/api/version >/dev/null 2>&1 && return
  pkill -f "18434:127.0.0.1:11434"; sleep 2
  nohup "${SSH[@]}" -o ExitOnForwardFailure=yes -N -L 18434:127.0.0.1:11434 -L 18080:127.0.0.1:8080 > $S/tunnel.log 2>&1 &
  sleep 6; log "tunnel restarted"
}
tunnelb() {
  curl -s -m 10 http://127.0.0.1:18080/health >/dev/null 2>&1 && return
  pkill -f "18434:127.0.0.1:11434"; sleep 2
  nohup "${SSH[@]}" -o ExitOnForwardFailure=yes -N -L 18434:127.0.0.1:11434 -L 18080:127.0.0.1:8080 > $S/tunnel.log 2>&1 &
  sleep 6; log "tunnel restarted (B)"
}
COMMON=(--backend openai --tasks 01-10 --attempts 3 --temperature 0.2 --max-tokens 32000 --timeout 600)
log "round2b start"
tunnel; uv run python scripts/probe.py http://127.0.0.1:18434/v1 qwen3.8-27b-q5km:latest > probe_a2.txt 2>&1
for i in 1 2; do tunnel; uv run bench run --label qwen3.8-27b-q5km-xhigh-3090 --base-url http://127.0.0.1:18434/v1 --model qwen3.8-27b-q5km:latest "${COMMON[@]}" --reasoning-effort xhigh >> run_a2.log 2>&1; done
log "A2 done"
"${SSH[@]}" 'bash /workspace/start_flint.sh' > b_setup.txt 2>&1
log "B prepared: $(grep -E 'READY|FAILED' b_setup.txt)"
if grep -q READY b_setup.txt; then
  tunnelb; uv run python scripts/probe.py http://127.0.0.1:18080/v1 flint > probe_b.txt 2>&1
  for i in 1 2; do tunnelb; uv run bench run --label flint-q5kxl-ncpumoe-3090 --base-url http://127.0.0.1:18080/v1 --model flint "${COMMON[@]}" >> run_b.log 2>&1; done
  "${SSH[@]}" 'grep -E "prompt eval time|^ *eval time" /workspace/flint_server.log' > flint_timings.txt 2>&1
fi
log "B done"
R=(); for d in qwen3.8-27b-3090 qwen3.8-27b-q4km-xhigh-3090 qwen3.8-27b-q5km-xhigh-3090 flint-q5kxl-ncpumoe-3090; do [ -s results/$d/attempts.jsonl ] && R+=(results/$d); done
uv run bench report "${R[@]}" -o reports/report_round2.md >> pipeline.log 2>&1
log "PIPELINE_DONE"
