#!/usr/bin/env python3

"""
make_macro.py

Writes a remage macro that reads a pre-generated primaries file
(from generate_primaries.py) and runs all of its events.

Total events = N_voxels * photons_per_voxel, where photons_per_voxel is
set by the regime (hf = 5000, lf = 1500) -- the same values as
generate_primaries.py.


Example:
    python3 make_macro.py --n-voxels 100 --regime hf \\
        --lh5-file primaries_100.lh5 --output-file macro_100.mac
"""


import argparse
import sys


REGIMES = {"hf": 5000, "lf": 1500}   # keep in sync with generate_primaries.py


TEMPLATE = """\
# Turn on optical physics.
/RMG/Processes/OpticalPhysics true
/RMG/Processes/OpticalPhysicsMaxOneWLSPhoton true
/RMG/Geometry/RegisterDetectorsFromGDML Optical
/RMG/Geometry/GDMLDisableOverlapCheck true
/run/initialize

# Output settings
/RMG/Output/NtuplePerDetector false
/RMG/Output/Vertex/StorePrimaryParticleInformation false
/RMG/Output/Vertex/StoreSinglePrecisionEnergy true
/RMG/Output/Vertex/StoreSinglePrecisionPosition true
/RMG/Output/Vertex/StorePrimaryMomentum true
/RMG/Output/Vertex/StoreSinglePrecisionMomentum true

# Use pre-generated primaries file
/RMG/Generator/Confine FromFile
/RMG/Generator/Confinement/FromFile/FileName {filename}

/RMG/Generator/Select FromFile
/RMG/Generator/FromFile/FileName {filename}

# {n_voxels} voxels * {n_events} events per voxel ({regime})
/run/beamOn {events_total}
"""


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    p.add_argument("--n-voxels", "-N", type=int, required=True,
                   help="number of voxels (same as passed to generate_primaries.py)")

    p.add_argument("--regime", choices=sorted(REGIMES), required=True,
                   help="hf = 5000 photons/voxel, lf = 1500 photons/voxel")

    p.add_argument("--lh5-file", required=True,
                   help="primaries file name as remage should see it")

    p.add_argument("--output-file", default="macro.mac",
                   help="macro file to write (default: macro.mac)")

    args = p.parse_args()


    if args.n_voxels < 1:
        sys.exit("ERROR: --n-voxels must be >= 1")

    n_events = REGIMES[args.regime]

    macro = TEMPLATE.format(
        filename=args.lh5_file,
        n_voxels=args.n_voxels,
        n_events=n_events,
        regime=args.regime,
        events_total=args.n_voxels * n_events,
    )

    with open(args.output_file, "w") as f:
        f.write(macro)

    print(f"Wrote {args.output_file}: {args.n_voxels * n_events} events "
          f"({args.n_voxels} voxels x {n_events}), primaries file {args.lh5_file}")


if __name__ == "__main__":
    main()
