# Hosted recovery and compatible-image rollback

[Receipt](receipt.json) records a coordinated integrity-checked private backup, restoration into unused paths on an isolated Railway volume, current → compatible prior → current images, unchanged state and saved-answer reads. Terminal effect states remain intact; recovery effects remain blocked. The compatibility image uses the prior Git revision with exact source/schema metadata patches. No production history was overwritten, no provider calls or Google effects were executed.

The first temporary-service build used Railpack because its Docker path was missing. The maintenance configuration was not applied by the new service; no stopped-worker claim is made. Restoration instead used immutable backup files and a never-opened target directory, while the clone’s unrelated empty store remained untouched. Initial auth probes used an invalid fixture owner UUID; corrected reads pass. Temporary resources are removed after qualification.
