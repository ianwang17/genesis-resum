#!/bin/bash

#SBATCH --job-name=primaries

#SBATCH --output=logs/%x_%j.out      # NOTE: the logs/ directory must exist before sbatch

#SBATCH --time=1:00:00

#SBATCH --cpus-per-task=4

#SBATCH --mem=16G

# If working on a cluster which needs these (eg NERSC):
##SBATCH --partition=YOUR_PARTITION
##SBATCH --account=YOUR_ACCOUNT

#
# Pipeline: generate_primaries.py -> make_macro.py -> remage (apptainer)
#
# Usage:
#   sbatch run_pipeline.sh <centers.csv> <hf|lf> <N_voxels> <voxel_size_mm>

#

# Example:

#   mkdir -p logs

#   sbatch run_pipeline.sh file3_centers.csv hf 100 5

#

# Job arrays work too; each task gets its own seed and output names:

#   sbatch --array=0-9 run_pipeline.sh file3_centers.csv hf 100 5

#

# Optional environment overrides:

#   SEED=42            RNG seed (default: $SLURM_ARRAY_TASK_ID if an array, else random)

#   GDML=...           geometry file (default: gdmls/l1000.gdml)

#   REMAGE_CMD=...     command used to launch remage (default: "apptainer exec remage-custom.sif remage")

#   SCRIPT_DIR=...     where generate_primaries.py / make_macro.py live

#                      (default: the directory you ran sbatch from)



set -euo pipefail



# ── Inputs ────────────────────────────────────────────────────────

if [ "$#" -ne 4 ]; then

    echo "Usage: sbatch $0 <centers.csv> <hf|lf> <N_voxels> <voxel_size_mm>" >&2

    exit 1

fi

CENTERS="$1"

REGIME="$2"

N_VOXELS="$3"

VOXEL_SIZE="$4"



case "$REGIME" in

    hf|lf) ;;

    *) echo "ERROR: regime must be 'hf' or 'lf' (got '$REGIME')" >&2; exit 1 ;;

esac

[ -f "$CENTERS" ] || { echo "ERROR: centers file not found: $CENTERS" >&2; exit 1; }



# ── Settings ──────────────────────────────────────────────────────

cd "${SLURM_SUBMIT_DIR:-$PWD}"

SCRIPT_DIR="${SCRIPT_DIR:-$PWD}"

GDML="${GDML:-gdmls/l1000.gdml}"

REMAGE_CMD="${REMAGE_CMD:-apptainer exec remage-custom.sif remage}"



module load apptainer   
# module load python


JOB_TAG="${SLURM_JOB_ID:-local}"

[ -n "${SLURM_ARRAY_TASK_ID:-}" ] && JOB_TAG="${JOB_TAG}_${SLURM_ARRAY_TASK_ID}"



BASE="${REGIME}_N${N_VOXELS}_v${VOXEL_SIZE}mm_${JOB_TAG}"

PRIMARIES="primaries_${BASE}.lh5"

MACRO="macro_${BASE}.mac"

OUTPUT="output_${BASE}.lh5"

REMAGE_LOG="remage_${BASE}.log"



SEED="${SEED:-${SLURM_ARRAY_TASK_ID:-}}"

SEED_ARGS=()

[ -n "$SEED" ] && SEED_ARGS=(--seed "$SEED")



echo "=== Pipeline $BASE ==="

echo "centers=$CENTERS regime=$REGIME N=$N_VOXELS voxel_size=${VOXEL_SIZE}mm seed=${SEED:-random}"



# ── 1. Generate primaries ─────────────────────────────────────────

pixi run python3 "$SCRIPT_DIR/scripts/generate_primaries.py" --n-voxels "$N_VOXELS" --voxel-size "$VOXEL_SIZE" --centers-file "$CENTERS" --regime "$REGIME" --output-file "$PRIMARIES" "${SEED_ARGS[@]}"


# ── 2. Write macro (same N / regime / file as step 1) ─────────────

pixi run python3 "$SCRIPT_DIR/scripts/make_macro.py" --n-voxels "$N_VOXELS" --regime "$REGIME" --lh5-file "$PRIMARIES" --output-file "$MACRO"



# ── 3. Run remage ─────────────────────────────────────────────────

# Don't abort on a remage failure: we still want to print its log.

set +e

$REMAGE_CMD --flat-output -g "$GDML" -o "$OUTPUT" -- "$MACRO" 2>&1 | tee "$REMAGE_LOG"

STATUS=${PIPESTATUS[0]}

set -e



# ── 4. Print the log ──────────────────────────────────────────────

echo

echo "=== remage log ($REMAGE_LOG), exit status $STATUS ==="

cat "$REMAGE_LOG"



exit "$STATUS"
