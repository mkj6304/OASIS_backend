
from gdrive_uploader import create_drive_service

try:
    service = create_drive_service()

    result = service.about().get(
        fields="user(displayName,emailAddress),storageQuota"
    ).execute()

    print("\nGoogle Drive connection successful!")
    print("Account:", result["user"]["emailAddress"])
    print("Name:", result["user"]["displayName"])

except Exception as e:
    print("\nGoogle Drive connection failed:")
    print(e)
