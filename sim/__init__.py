"""CoastEye drone-mission simulator (Greenathon bonus "Expérimentation UAV par simulation").

A simulated survey flight over a field built from real held-out drone tiles. The litter model runs on the real
board (an Android phone) in the loop; the ground station geo-references and merges its detections into a litter map
and scores that map against the dataset's own outlines.

Modules: config (camera, drone, site), field (build the survey field), plan (survey lines and camera triggers),
flight (drone kinematics, wind, GNSS, battery), camera (frame capture and tiling), geo (masks -> map items),
score (map vs ground truth), board (link to the board), mission (one mission run), server (HTTP + WebSocket).
"""
