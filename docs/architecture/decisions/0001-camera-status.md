# 0001: Camera status comes from periodic reports of ingest

Date: 2026-12-24. Status: accepted.

## Context

The user needs to see whether a camera works. Only ingest holds the connection of a device, and devices never talk to
the Backend for video.

## Decision

- Every 10 s ingest sends the Backend the ids of the cameras that delivered a valid frame since the previous report
  (`POST /api/v1/internal/cameras/seen`).
- The Backend stores the time of the report, by its own clock, in `cameras.last_seen_at`.
- A camera is online if it was seen in the last 30 s. This is computed when the camera is read and never stored.

## Why not connect and disconnect events

A lost "disconnected" event, or a crash of ingest, would leave a camera online forever. With reports silence means
offline, and one or two lost reports change nothing.

## Consequences

- A camera that stops is shown as offline with a delay of up to about 40 s.
- If ingest or its connection to the Backend fails, all cameras become offline, even if video still works.
- A failed report never interrupts video.
- The firmware and the device protocol do not change.
