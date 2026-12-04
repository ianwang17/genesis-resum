# Code for the RESuM Project

## Installation
Clone into the repository, then you will need to set up the pixi environment with ```pixi install```. Then make the custom remage install container with:
```
apptainer build remage-custom.sif remage-custom.def
```
Check that it worked with:
```
apptainer exec remage-custom.sif remage --version
```

## Usage
The code runs in three steps: 
1. Creates a list of valid voxels as indices in a specified region. This code was adapted from Sofia's repo: ```https://github.com/sofia-calgaro/secondment-lbnl-genesis/tree/main```.
2. Convert the voxel indices to physical gdml coordinates.
3. Randomly sample from the list of valid voxels, then generate a primaries file and macro file, and runs remage.

### Step 1: ```training-data/scripts/make_voxel_space.py```
* Following instructions taken from Sofia's description.

This script builds the full voxel grid inside a selected box, removes voxels:
- outside the ULAr volume,
- partially or fully overlapping the dead mass,
- outside the allowed geometry as determined from the GDML profile and/or Geant4 checks.

Example:
```
pixi run python secondment-lbnl-genesis/voxel_and_sims/make_voxel_space.py \
  --vox 5 --xrange -957 957 --yrange -957 957 --zrange -1350 1500 \
  --gdml /dvs_ro/cfs/cdirs/m2676/users/calgaro/uzh/secondment/optmap_demo/l1000.gdm --dead-check --dead-bbox -850 850 -850 850 -1000 1500 \
  --out dead_mass_z1500mm_5mm.csv.gz --radius 957 --max-voxels 300000000
```

Important notes:
- ```--dead-bbox``` limits the expensive dead-volume check to a smaller box.
- Output files are written with the same prefix as ```--out```:
- ```<out>``` - voxel-space file
  - ```<out stem>_qc.pdf```
  - ```<out stem>_dead_voxels.csv.gz```
  - ```<out stem>_partial_voxels.csv.gz```
additional removal metadata / summary files
For dead-mass rejection, the code uses the 8-corner rule: keep the voxel if at least one corner remains inside the ULAr volume; remove the voxel if all 8 corners fall in dead material / support structure (being more conservative by reducing the voxel edge by 0.05 mm per side)

### Step 2: ```training-data/scripts/convert_index_to_space.py```
Converts the global index list produced in Step 1 to physical coordinates passed to the primaries generator.

Usage:
```
pixi run python training-data/scripts/convert_index_to_space.py <output_from_step1.csv.gz> <voxel_length_in_mm>
```

### Step 3: ```training-data/scripts/submit_fromfile.sh```
Submits a SLURM job which runs the following scripts:
- ```generate_primaries.py``` Generates an lh5 file of either 5000 (hf) or 1500 (lf) photons randomly distributed in a voxel, whose center is read in from the output of ```convert_index_to_space.py``` in Step 2. Repeats for a user-input of randomly selected voxels from the full list.
- ```make_macro.py``` Creates a macro file which updates the name of the generated primary file and the number of primaries to set for /run/beamOn {# of primaries}

The slurm submission itself should look like the following:
```
sbatch training-data/scripts/submit_fromfile.sh <voxel-centers.csv> <hf or lf> <# of voxels> <voxel length in mm>
```

Example for an hf run of 10,000 5mm^3 voxels loaded in from a volume at x, y, z, = [(-1, 1), (-1, 1), (-1, 1)]:
```
sbatch training-data/scripts/submit_fromfile.sh x-1+1_y-1+1_z-1+1_centers.csv hf 10000 5
```

```generate_primaries.py``` and ```make_macro.py``` have standalone usage. Example usage:
```
pixi run python training-data/scripts/generate-primaries.py -N <# voxels> --voxel-size <side-length in mm> --centers-file <output from Step 2> --regime <hf, lf> --seed <int>
```
```
pixi run python training-data/scripts/make_macro.py -N <# voxels> --regime <hf, lf> --lh5-file <output from generate_primaries.py> --output-file <output-file.mac>
```
