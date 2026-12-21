set -eu
d=target/review/a6-mixed/checks
b=../solidgrad-benchmarks/results/architecture
m=$b/a6-memory-7444ec77
mkdir -p "$d"
for f in setup.sh build.sh validate.sh; do
  sed 's@target/review/a6-memory@target/review/a6-mixed/checks@g' "$m/$f" >"$d/$f"
done
bash "$d/setup.sh"
