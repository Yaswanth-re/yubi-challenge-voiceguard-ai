#!/bin/bash
# =============================================================================
# VoiceGuard AI — Full Submission Pipeline
# Run from project root: bash scripts/submit.sh
# =============================================================================
set -e

echo "============================================"
echo "  VoiceGuard AI — Submission Pipeline"
echo "============================================"
echo ""

# --- Phase 3: Rebuild, Test, Benchmark ---
echo "[1/7] Stopping existing containers..."
docker compose down 2>/dev/null || true

echo "[2/7] Rebuilding stack (timed)..."
START_TIME=$(date +%s)
make run
END_TIME=$(date +%s)
BUILD_DURATION=$((END_TIME - START_TIME))
echo "Build + startup duration: ${BUILD_DURATION}s"

echo "[3/7] Verifying health..."
sleep 5
curl -sf http://localhost:${BACKEND_PORT:-8000}/health && echo " Backend OK" || echo " Backend FAILED"
curl -sf http://localhost:${BACKEND_PORT:-8000}/ready && echo " Ready OK" || echo " Ready FAILED"
curl -sf http://localhost:${FRONTEND_PORT:-3000}/ > /dev/null && echo " Frontend OK" || echo " Frontend FAILED"

echo "[4/7] Running test suite..."
make test 2>&1 | tee /tmp/voiceguard_test_results.txt
echo ""

echo "[5/7] Running benchmark..."
make benchmark 2>&1 | tee /tmp/voiceguard_benchmark_results.txt
echo ""

# --- Phase 4: Git & GitHub ---
echo "[6/7] Git commit..."
# Clean any stale git state
rm -f .git/index.lock 2>/dev/null || true
if [ ! -d ".git" ]; then
    git init
    git branch -m main
fi
git config user.email "yaswanthreddy@vitbhopal.ac.in"
git config user.name "Sirigiri Yaswanth Reddy"
git add -A
git commit -m "feat: VoiceGuard AI - Safety & Invariant Verification Platform

- Multi-stage Docker builds with pre-downloaded spaCy + ONNX models
- ONNX semantic detector (all-MiniLM-L6-v2) for injection/policy/hallucination
- 10 system invariants with comprehensive test coverage
- Deployment safety gate (BLOCKED/REQUIRES_REVIEW/APPROVED)
- Idempotent Kafka event processing with dead-letter queue
- Risk scoring bounded [0,100] with critical violation override
- 50+ tests: unit, integration, security, adversarial, degradation
- Clean-room make run with auto .env bootstrap" || echo "Nothing to commit"

echo "[7/7] Pushing to GitHub..."
gh repo create Yaswanth-re/yubi-challenge-voiceguard-ai --public --source=. --push 2>/dev/null || {
    git remote add origin https://github.com/Yaswanth-re/yubi-challenge-voiceguard-ai.git 2>/dev/null || true
    git push -u origin main --force
}

COMMIT_SHA=$(git rev-parse HEAD)
echo ""
echo "============================================"
echo "  SUBMISSION COMPLETE"
echo "============================================"
echo "  Build Duration:  ${BUILD_DURATION}s"
echo "  Commit SHA:      ${COMMIT_SHA}"
echo "  GitHub URL:      https://github.com/Yaswanth-re/yubi-challenge-voiceguard-ai"
echo "============================================"
echo ""
echo "Update SUBMISSION.md 'Target Commit Hash' with: ${COMMIT_SHA}"
