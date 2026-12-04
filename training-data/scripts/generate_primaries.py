#!/usr/bin/env python3

"""

generate_primaries.py



Pre-generates optical photon primaries for N randomly chosen voxels and writes

them to an LH5 (LEGEND HDF5) file for use with remage's FromFile generator.



Voxels are drawn (without replacement) from a reference CSV of valid voxel

centres (columns x_mm,y_mm,z_mm). For each chosen voxel, photons are placed

uniformly at random inside the cube  centre +/- voxel_size/2  in x, y, z.



Photons per voxel are set by the regime:  hf = 5000,  lf = 1500.



Layout of the output file (unchanged):



    [PARENT_GROUP/]pos   table{xloc,yloc,zloc}

    [PARENT_GROUP/]kin   table{ekin,g4_pid,px,py,pz,time,n_part}



Example:



    python3 generate_primaries.py --n-voxels 100 --voxel-size 5 \\

        --centers-file file3_centers.csv --regime hf --seed 42 \\

        --output-file primaries_100.lh5

"""



import argparse

import sys



import numpy as np

import h5py



REGIMES = {"hf": 5000, "lf": 1500}   # photons per voxel

MM_TO_M = 1e-3





def parse_args():

    p = argparse.ArgumentParser(

        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    p.add_argument("--n-voxels", "-N", type=int, required=True,

                   help="number of voxels to randomly select from the CSV")

    p.add_argument("--voxel-size", type=float, required=True,

                   help="voxel side length in mm (cubes); same units as the CSV")

    p.add_argument("--centers-file", required=True,

                   help="CSV of valid voxel centres with columns x_mm,y_mm,z_mm")

    p.add_argument("--regime", choices=sorted(REGIMES), required=True,

                   help="hf = 5000 photons/voxel, lf = 1500 photons/voxel")

    p.add_argument("--photon-energy-ev", type=float, default=9.68,

                   help="128 nm VUV, eV (default: 9.68)")

    p.add_argument("--photon-sigma-ev", type=float, default=0.22,

                   help="gaussian width, eV (default: 0.22)")

    p.add_argument("--g4-pid", type=int, default=-22,

                   help="Geant4 PDG code for opticalphoton (default: -22)")

    p.add_argument("--output-file", default="primaries.lh5",

                   help=".lh5 or .hdf5, both are plain HDF5 (default: primaries.lh5)")

    p.add_argument("--parent-group", default="vtx",

                   help="'' -> pos/kin at file root (default: vtx)")

    p.add_argument("--compression", default="gzip",

                   help="h5py compression filter, or 'none' to disable (default: gzip)")

    p.add_argument("--seed", type=int, default=None,

                   help="RNG seed; omit for a fresh seed each run "

                        "(for SLURM arrays, pass e.g. $SLURM_ARRAY_TASK_ID)")

    return p.parse_args()





# ── CONFIGURATION ─────────────────────────────────────────────────

args = parse_args()



N_VOXELS     = args.n_voxels

VOXEL_SIZE   = args.voxel_size * MM_TO_M      # metres (output positions are in m)

REGIME       = args.regime

N_EVENTS     = REGIMES[REGIME]                # photons per voxel



PHOTON_ENERGY_EV  = args.photon_energy_ev     # 128 nm VUV, eV

PHOTON_SIGMA_EV   = args.photon_sigma_ev      # gaussian width, eV

EV_TO_KEV         = 1e-3                      # eV -> keV



# Geant4 PDG encoding for opticalphoton -- verify against your remage output

G4_PID_OPTICAL_PHOTON = args.g4_pid



OUTPUT_FILE   = args.output_file

PARENT_GROUP  = args.parent_group

COMPRESSION   = None if args.compression.lower() == "none" else args.compression



RANDOM_SEED  = args.seed

# ──────────────────────────────────────────────────────────────────



rng = np.random.default_rng(RANDOM_SEED)



# column name -> unit, grouped by subtable

POS_COLUMNS = {"xloc": "m", "yloc": "m", "zloc": "m"}

KIN_COLUMNS = {

    "ekin":   "keV",

    "g4_pid": None,

    "px":     None,

    "py":     None,

    "pz":     None,

    "time":   "ns",

    "n_part": None

}





def load_centers(path):

    """Read x_mm,y_mm,z_mm CSV -> (M,3) array of centres in metres."""

    try:

        arr = np.genfromtxt(path, delimiter=",", names=True)

        centers = np.column_stack([arr["x_mm"], arr["y_mm"], arr["z_mm"]])

    except (ValueError, KeyError) as e:

        sys.exit(f"ERROR: could not read x_mm,y_mm,z_mm columns from {path}: {e}")

    if not np.isfinite(centers).all():

        sys.exit(f"ERROR: {path} contains non-numeric/NaN entries")

    return centers * MM_TO_M





def select_voxels(centers, n):

    """Pick n distinct voxel centres uniformly at random."""

    if n > len(centers):

        sys.exit(f"ERROR: requested {n} voxels but {args.centers_file} "

                 f"only contains {len(centers)}")

    idx = rng.choice(len(centers), size=n, replace=False)

    return centers[idx]





def sample_positions_in_voxel(cx, cy, cz, n):

    h = VOXEL_SIZE / 2

    return (

        cx + rng.uniform(-h, h, n),

        cy + rng.uniform(-h, h, n),

        cz + rng.uniform(-h, h, n),

    )





def sample_isotropic_momenta(energy_kev):

    n         = energy_kev.size

    cos_theta = rng.uniform(-1, 1, n)

    phi       = rng.uniform(0, 2 * np.pi, n)

    sin_theta = np.sqrt(1 - cos_theta ** 2)

    p = energy_kev

    return (

        p * sin_theta * np.cos(phi),

        p * sin_theta * np.sin(phi),

        p * cos_theta,

    )





def write_table(parent, name, columns, data):

    """Write one LH5 table (HDF5 group) with one dataset per column."""

    grp = parent.create_group(name)

    grp.attrs["datatype"] = "table{" + ",".join(columns) + "}"

    for col, unit in columns.items():

        ds = grp.create_dataset(

            col, data=data[col],

            compression=COMPRESSION, chunks=True if COMPRESSION else None,

        )

        ds.attrs["datatype"] = "array<1>{real}"

        if unit is not None:

            ds.attrs["units"] = unit

    return grp





# ── Generate ──────────────────────────────────────────────────────



all_centers    = load_centers(args.centers_file)

voxel_centers  = select_voxels(all_centers, N_VOXELS)

print(f"Selected {N_VOXELS} of {len(all_centers)} voxels from {args.centers_file} "

      f"(regime={REGIME}: {N_EVENTS} photons/voxel, voxel size={args.voxel_size} mm)")



chunks = {c: [] for c in [*POS_COLUMNS, *KIN_COLUMNS]}



for v, (cx, cy, cz) in enumerate(voxel_centers):

    n = N_EVENTS

    x, y, z = sample_positions_in_voxel(cx, cy, cz, n)

    e_kev   = np.maximum(0, rng.normal(PHOTON_ENERGY_EV, PHOTON_SIGMA_EV, n)) * EV_TO_KEV

    mpx, mpy, mpz = sample_isotropic_momenta(e_kev)



    chunks["xloc"].append(x)

    chunks["yloc"].append(y)

    chunks["zloc"].append(z)

    chunks["ekin"].append(e_kev)

    chunks["g4_pid"].append(np.full(n, G4_PID_OPTICAL_PHOTON, dtype=np.int32))

    chunks["px"].append(mpx)

    chunks["py"].append(mpy)

    chunks["pz"].append(mpz)

    chunks["time"].append(np.zeros(n))

    chunks["n_part"].append(np.ones(n, dtype=np.int32))



    print(f"  Voxel {v+1:3d}/{N_VOXELS}  centre: x={cx:+.4f}  y={cy:+.4f}  z={cz:+.4f}")



data = {k: np.concatenate(v) for k, v in chunks.items()}

total = N_VOXELS * N_EVENTS



# ── Write LH5 / HDF5 (unchanged) ──────────────────────────────────



with h5py.File(OUTPUT_FILE, "w") as f:

    if PARENT_GROUP:

        root = f.create_group(PARENT_GROUP)

        #root.attrs["datatype"] = "table{pos,kin}"

    else:

        root = f



    write_table(root, "pos", POS_COLUMNS, data)

    write_table(root, "kin", KIN_COLUMNS, data)



print(f"\nWrote {total} primaries ({N_VOXELS} voxels x {N_EVENTS} events) to {OUTPUT_FILE}")
