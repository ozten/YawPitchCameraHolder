# Face tracker

Shows the iPhone's front camera, draws a square around your face, and drives
the mount's yaw and pitch to keep the face centered.

## Run

On a computer on the same network as the mount and the phone:

    node tracker/server.mjs

Open the printed `https://…:8443/` address in Safari on the iPhone, accept the
self-signed certificate warning (Show Details → visit this website), then tap
**Start**.

The mount address defaults to `192.168.7.40`; override with
`MOUNT_HOST=… node tracker/server.mjs`.

## Why a server

Safari only allows camera access on HTTPS pages, and an HTTPS page cannot call
the mount's plain-HTTP API directly. `server.mjs` serves the page over HTTPS
and relays `/api/yaw`, `/api/pitch` and `/api/status` to the mount.

## Tuning

Constants are at the top of the script in `index.html`. The search sweep
(±20° on both axes when no face is seen) is off by default: set
`SEARCH_ENABLED = true` to turn it on.
