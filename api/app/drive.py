import io
import re

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


FOLDER_RE = re.compile(r"/folders/([a-zA-Z0-9_-]+)")


def extract_folder_id(folder_link: str) -> str:
    match = FOLDER_RE.search(folder_link)
    if match:
        return match.group(1)
    if re.fullmatch(r"[a-zA-Z0-9_-]{10,}", folder_link):
        return folder_link
    raise ValueError("Invalid Google Drive folder link or ID")


def get_drive_service(access_token: str):
    creds = Credentials(token=access_token)
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def list_images_in_folder(drive, folder_id: str) -> list[dict]:
    query = f"'{folder_id}' in parents and trashed = false and mimeType contains 'image/'"
    files: list[dict] = []
    page_token = None
    while True:
        resp = (
            drive.files()
            .list(
                q=query,
                fields="nextPageToken, files(id, name, mimeType)",
                pageToken=page_token,
                pageSize=200,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute()
        )
        files.extend(resp.get("files", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return files


def download_file_bytes(drive, file_id: str) -> bytes:
    request = drive.files().get_media(fileId=file_id, supportsAllDrives=True)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return fh.getvalue()


def create_subfolder(drive, parent_id: str, name: str) -> str:
    meta = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_id],
    }
    folder = drive.files().create(body=meta, fields="id", supportsAllDrives=True).execute()
    return folder["id"]


def copy_file_to_folder(drive, file_id: str, new_name: str, folder_id: str):
    drive.files().copy(
        fileId=file_id,
        body={"name": new_name, "parents": [folder_id]},
        supportsAllDrives=True,
    ).execute()
