# TODO: Implement Notification Redirects and Restrict Request Creation for Professionals

## Tasks
- [x] Add `redirect_url` field to `Notification` model in `core/models.py`
- [x] Run Django migration for the new field
- [x] Update `propose_to_request` view to set `redirect_url` for client notifications
- [x] Update `accept_proposal` view to set `redirect_url` for professional notifications
- [x] Update `mark_notification_read` view to use the stored `redirect_url`
- [x] Add user type check in `request_create` view to restrict to clients only
- [x] Test the changes: Django system check passed, no issues found
