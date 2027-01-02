"""Support the carrying arm with the full deltoid from Jade's open-hand pose.
This mesh borrows an atlas region, so the lite and full atlases stay identical.
"""
def fit_upper_arm(skeleton):
    slots = skeleton["slots"]
    arm = next(s for s in slots if s["name"] == "arm_throw")
    # The carried bottle and its elbow stay in front. Only the open-hand pose
    # is visible when she releases. Both use the same attachment timeline.
    slots.remove(arm)
    slots.insert(next(i for i, s in enumerate(slots) if s["name"] == "arm_r"), arm)
    arm["attachment"] = "upperR"
    source = skeleton["skins"][0]["attachments"]["arm_throw"]
    w, h = source["arm_throw"]["width"], source["arm_throw"]["height"]
    shoulder = next(i for i, b in enumerate(skeleton["bones"]) if b["name"] == "shoulderR")
    uv, vertices, triangles = [], [], []
    # source column and centreline, then centre of the matching cross section
    # on shoulderR and its local width scale, all in skeleton units.
    bands = [(12, 46, -14, 19, .66), (36, 52, -9, -4, .82),
             (62, 60, -3, -33, .97), (92, 64, 3, -66, 1.02),
             (110, 66, 10, -91, .96), (121, 67, 17, -112, .71),
             (127, 68, 20, -124, .27)]
    for i, (u, centre, x, y, scale) in enumerate(bands):
        for v in [10, 116]:
            uv.extend([round(u / w, 6), round(v / h, 6)])
            vertices.extend([1, shoulder, round(x + (centre-v)*scale, 3), y, 1])
        if i:
            n = 2*i
            triangles.extend([n-2, n, n-1, n-1, n, n+1])
    source["upperR"] = dict(type="mesh", path="arm_throw", uvs=uv, vertices=vertices,
                            triangles=triangles, hull=0, width=w, height=h)
    for clip in skeleton["animations"].values():
        for frame in clip["slots"]["arm_throw"]["attachment"]:
            if not frame["name"]:
                frame["name"] = "upperR"
