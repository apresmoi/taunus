"""Pictures of meshes: free views, and views through the solved camera of a photo. Millimetres in, PNG or arrays out."""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import MORE_PHOTOS, ORIGINALS, PUBLISHED

import numpy as np
import vtk
from scipy.spatial.transform import Rotation
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
vtk.vtkObject.GlobalWarningDisplayOff()


def polydata(points, faces):
    data, p, cells = vtk.vtkPolyData(), vtk.vtkPoints(), vtk.vtkCellArray()
    p.SetData(numpy_to_vtk(np.ascontiguousarray(points, np.float32), deep=True))
    data.SetPoints(p)
    cells.SetCells(len(faces), numpy_to_vtkIdTypeArray(np.hstack([np.full((len(faces), 1), 3), faces]).ravel().astype(np.int64), deep=True))
    data.SetPolys(cells)
    return data


def actor(mesh, colour, opacity=1., matrix=None, crease=38):
    points, normals, faces = mesh.shaded(crease) if hasattr(mesh, "shaded") else mesh
    data = polydata(points, faces)
    data.GetPointData().SetNormals(numpy_to_vtk(np.ascontiguousarray(normals, np.float32), deep=True))
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(data)
    out = vtk.vtkActor()
    out.SetMapper(mapper)
    look = out.GetProperty()
    look.SetColor(*colour)
    look.SetOpacity(opacity)
    look.SetInterpolationToPhong()
    look.SetAmbient(.22)
    look.SetDiffuse(.85)
    look.SetSpecular(.10)
    look.SetSpecularPower(20)
    if matrix is not None:
        m = vtk.vtkMatrix4x4()
        for i in range(4):
            for j in range(4):
                m.SetElement(i, j, float(matrix[i][j]))
        out.SetUserMatrix(m)
    return out


def shoot(actors, size, place, background=(.93, .94, .95), samples=8):
    """Draws the actors; place(camera) sets the viewpoint. Returns an image array (height, width, 3)."""
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(*background)
    for a in actors:
        renderer.AddActor(a)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(samples)
    window.SetSize(*size)
    window.AddRenderer(renderer)
    camera = renderer.GetActiveCamera()
    place(renderer, camera)
    renderer.RemoveAllLights()
    f, up = np.array(camera.GetDirectionOfProjection()), np.array(camera.GetViewUp())
    right = np.cross(f, up)
    for direction, strength in ((-f + .8 * up - .7 * right, .72), (-f * .8 + .2 * up + .9 * right, .38), (f * .4 + up, .25)):
        light = vtk.vtkLight()
        light.SetLightTypeToSceneLight()
        light.SetPositional(False)
        light.SetFocalPoint(0, 0, 0)
        light.SetPosition(*direction)
        light.SetIntensity(strength)
        renderer.AddLight(light)
    window.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.ReadFrontBufferOff()
    grab.Update()
    image = grab.GetOutput()
    w, h, _ = image.GetDimensions()
    picture = vtk_to_numpy(image.GetPointData().GetScalars()).reshape(h, w, -1)[::-1, :, :3].copy()
    window.Finalize()
    return picture


def from_direction(direction, up=(0, 1, 0), focus=None, height=None, perspective=18.):
    """A viewpoint on the given side of the parts, fitted closely to them unless focus and height (mm) are given."""
    def place(renderer, camera):
        d = np.asarray(direction, float) / np.linalg.norm(direction)
        camera.SetViewAngle(perspective)
        slope = np.tan(np.radians(perspective / 2))
        if focus is None:
            right = np.cross(up, d)
            right /= np.linalg.norm(right)
            top = np.cross(d, right)
            points = []
            for a in renderer.GetActors():
                p = vtk_to_numpy(a.GetMapper().GetInput().GetPoints().GetData())[::3].astype(float)
                m = a.GetUserMatrix()
                if m:
                    m = np.array([[m.GetElement(i, j) for j in range(4)] for i in range(4)])
                    p = p @ m[:3, :3].T + m[:3, 3]
                points.append(p)
            p = np.vstack(points)
            width, tall = renderer.GetRenderWindow().GetSize()
            q = np.stack([p @ right, p @ top, p @ d], 1)
            middle, far = (q.min(0) + q.max(0)) / 2, 0.
            for _ in range(4):                                      # centre the picture as the lens sees it
                r = q - middle
                far = max((r[:, 2] + np.abs(r[:, 1]) / slope / .95).max(), (r[:, 2] + np.abs(r[:, 0]) / (slope * width / tall) / .95).max())
                seen = r[:, :2] / (far - r[:, 2])[:, None]
                middle[:2] += (seen.min(0) + seen.max(0)) / 2 * far
            at = middle[0] * right + middle[1] * top + middle[2] * d
        else:
            at, far = np.asarray(focus, float), height / 2 / slope
        camera.SetFocalPoint(*at)
        camera.SetPosition(*(at + d * far))
        camera.SetViewUp(*up)
        renderer.ResetCameraClippingRange()
    return place


def shared_frame():
    """models/frame.py, which reads the bodywork's measurements by the same name that ours have."""
    import measurements as M
    sys.modules["measurements"] = M.BODY
    try:
        import frame
    finally:
        sys.modules["measurements"] = M
    return frame


class Photo:
    """One of the car's photos with the camera that took it, in the car's frame in millimetres."""

    def __init__(self, time):
        import measurements as M
        again = json.loads((here / "underside-cameras.json").read_text())["cameras"]
        if time in again:                                       # under the front: solved again, and shifted so that the wheels lie over each other
            c = again[time]
            self.position = np.array(c["position"]) + M.UNDERSIDE_SHIFT
            self.rotation = Rotation.from_quat(c["quaternion"]).as_matrix()
            self.focal = c["focal"]
        else:
            frame = shared_frame()
            c = next(c for c in json.loads((PUBLISHED / "private/photos/cameras.json").read_text()) if c["file"][9:15] == time)
            self.position = frame.level_to_car([c["position"]])[0] * 1000
            self.rotation = (frame._place.inv() * Rotation.from_quat(c["quaternion"])).as_matrix()
            self.focal = c["focalPx"]
        self.time, self.file, self.turn, self.width, self.height = time, c["file"], c["exifOrientation"], c["width"], c["height"]

    def ray(self, pixel):
        """The direction in which a pixel of the upright photo looks."""
        x, y = pixel
        x, y = {1: (x, y), 3: (self.width - x, self.height - y), 6: (y, self.height - x), 8: (self.width - y, x)}[self.turn]
        d = np.array([(x - self.width / 2) / self.focal, (self.height / 2 - y) / self.focal, -1.])
        return self.rotation @ d / np.linalg.norm(d)

    def pixel(self, point):
        """Where a point of the car appears in the upright photo."""
        q = self.rotation.T @ (np.asarray(point) - self.position)
        x, y = self.width / 2 - self.focal * q[0] / q[2], self.height / 2 + self.focal * q[1] / q[2]
        return np.array({1: (x, y), 3: (self.width - x, self.height - y), 6: (self.height - y, x), 8: (y, self.width - x)}[self.turn])

    def picture(self, scale):
        """The photo without its lens distortion, turned as the sensor saw it, scaled to scale x the size in cameras.json."""
        import cv2
        path = next(p for p in (MORE_PHOTOS / self.file, ORIGINALS / self.file) if p.exists())
        raw = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)[:, :, ::-1]
        k = raw.shape[1] / 3200
        lens = np.array([[2176.3 * k, 0, 1600 * k], [0, 2172.2 * k, 747 * k], [0, 0, 1]])
        f, w, h = 2174.3 * scale, int(self.width * scale), int(self.height * scale)
        maps = cv2.initUndistortRectifyMap(lens, np.array([.0535, -.0583, .0009, .0045]), None, np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]]), (w, h), cv2.CV_32FC1)
        return cv2.remap(raw, *maps, cv2.INTER_AREA if scale < .8 else cv2.INTER_CUBIC)

    def upright(self, image):
        return np.rot90(image, {1: 0, 3: 2, 6: 3, 8: 1}[self.turn]).copy()

    def place(self, near=60., far=9000.):
        def f(renderer, camera):
            camera.SetPosition(*self.position)
            camera.SetFocalPoint(*(self.position - self.rotation[:, 2] * 100))
            camera.SetViewUp(*self.rotation[:, 1])
            camera.SetViewAngle(np.degrees(2 * np.arctan(self.height / 2 / self.focal)))
            camera.SetClippingRange(near, far)
        return f

    def render(self, actors, scale, background=(0, 0, 0)):
        return shoot(actors, (int(self.width * scale), int(self.height * scale)), self.place(), background, 4)
