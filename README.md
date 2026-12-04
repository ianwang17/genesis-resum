# Code for the RESuM Project

## Installation
Clone into the repository, then you will need to set up the pixi environment with ```pixi install```. Then make the custom remage install container with:
```
apptainer build remage-custom.sif remage-custom.def
```
Check that it worked with:
```
apptainer exec ~/resum/remage-custom.sif remage --version
```
