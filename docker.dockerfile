# Use a Windows base image matching your environment to generate Windows .exe
FROM python:3.13-windowsservercore-ltsc2022

# Set working directory
WORKDIR /app

# Copy your script and requirements
COPY Gui-based.py .

# Install your Python dependencies (add any others required)
RUN pip install --no-cache-dir pyinstaller shapely tkintermapview

# Run PyInstaller to create a one-folder exe
RUN pyinstaller --onefile --windowed Gui-based.py

# The compiled exe will be in /app/dist/Gui-based.exe
