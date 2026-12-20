from pathlib import Path
from zipfile import ZipFile
Path("dist").mkdir(exist_ok=True)
with ZipFile("dist/function.zip","w") as z:z.write("app.py","app.py")
print("dist/function.zip")
