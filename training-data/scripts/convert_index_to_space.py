import sys
import numpy as np
import pandas as pd

def voxel_centers(idx, vox_mm, gdml_offset=(0.0, 0.0, 0.0)):
    idx = np.asarray(idx, dtype=np.int64)
    return (idx + 0.5) * vox_mm + np.asarray(gdml_offset, float)

if __name__ == "__main__":
    path, vox = sys.argv[1], float(sys.argv[2])
    # pandas handles .gz automatically; comment="#" drops the metadata line,
    # and the first remaining line (ix,iy,iz) is used as the header
    df = pd.read_csv(path, comment="#")
    idx = df[["ix", "iy", "iz"]].to_numpy(dtype=np.int64)
    xyz = voxel_centers(idx, vox)
    out = path.replace(".csv.gz", "").replace(".csv", "") + "_centers.csv"
    np.savetxt(out, xyz, delimiter=",", header="x_mm,y_mm,z_mm", fmt="%.4f", comments="")
    print("wrote", out, xyz.shape)
