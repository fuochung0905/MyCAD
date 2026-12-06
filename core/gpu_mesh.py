# -*- coding: utf-8 -*-
"""
MyCAD GPU Mesh Acceleration Module with Multi-Resolution LOD Support
Provides hardware-accelerated VAO, VBO, and EBO across multiple LOD levels
(LOD 0 Full, LOD 1 Medium, LOD 2 Low, LOD 3 Proxy).
Zero CPU loops; dispatches directly to GPU hardware buffers per LOD level.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
from OpenGL import GL

try:
    from core.geometry import MeshData
    from .lod import LODGenerator, LOD_HIGH, LOD_MEDIUM, LOD_LOW, LOD_PROXY, LODMeshSet
except (ImportError, ValueError):
    from core.geometry import MeshData
    from core.lod import LODGenerator, LOD_HIGH, LOD_MEDIUM, LOD_LOW, LOD_PROXY, LODMeshSet


@dataclass
class GPUMeshLevel:
    """Stores the dedicated GPU VRAM buffer handles for a single LOD level."""
    lod_index: int = LOD_HIGH
    vao_faces: int = 0
    vao_edges: int = 0
    vbo_vertices: int = 0
    vbo_normals: int = 0
    ebo_triangles: int = 0
    vbo_edges: int = 0
    ebo_edges: int = 0
    num_tri_indices: int = 0
    num_edge_indices: int = 0
    reduction_ratio: float = 0.0


class GPUMesh:
    """
    Hardware GPU VRAM-resident mesh buffer supporting multi-resolution LODs.
    Each LOD level has its own dedicated VBO/EBO/VAO on the GPU, allowing
    instantaneous zero-latency switching during camera movement.
    """

    def __init__(self, mesh: MeshData, kind: str = "", parameters: dict | None = None):
        self.lod_levels: dict[int, GPUMeshLevel] = {}
        self.upload(mesh, kind, parameters or {})

    @property
    def num_tri_indices(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.num_tri_indices if lvl0 else 0

    @property
    def num_edge_indices(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.num_edge_indices if lvl0 else 0

    @property
    def vao_faces(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.vao_faces if lvl0 else 0

    @property
    def vao_edges(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.vao_edges if lvl0 else 0

    @property
    def vbo_vertices(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.vbo_vertices if lvl0 else 0

    @property
    def ebo_triangles(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.ebo_triangles if lvl0 else 0

    @property
    def ebo_edges(self) -> int:
        lvl0 = self.lod_levels.get(LOD_HIGH)
        return lvl0.ebo_edges if lvl0 else 0

    def upload(self, mesh: MeshData, kind: str = "", parameters: dict | None = None):
        """Generates LOD hierarchy and uploads buffers for all levels into GPU VRAM."""
        self.cleanup()

        # Generate multi-level LOD meshes
        lod_set = LODGenerator.generate_lods_for_object(kind, mesh, parameters or {})

        for lod_idx, lod_mesh in lod_set.levels.items():
            lvl = GPUMeshLevel(lod_index=lod_idx)
            lvl.reduction_ratio = lod_set.reduction_ratios.get(lod_idx, 0.0)
            self._upload_single_level(lvl, lod_mesh)
            self.lod_levels[lod_idx] = lvl

    def _upload_single_level(self, lvl: GPUMeshLevel, mesh: MeshData):
        """Uploads a specific LOD level's vertices, normals, and indices to GPU VRAM."""
        # 1. Vertices
        verts = np.ascontiguousarray(mesh.vertices, dtype=np.float32)
        if verts.size > 0:
            lvl.vbo_vertices = int(GL.glGenBuffers(1))
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_vertices)
            GL.glBufferData(GL.GL_ARRAY_BUFFER, verts.nbytes, verts, GL.GL_STATIC_DRAW)

        # 2. Normals
        normals = np.ascontiguousarray(mesh.normals, dtype=np.float32)
        if normals.size > 0:
            lvl.vbo_normals = int(GL.glGenBuffers(1))
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_normals)
            GL.glBufferData(GL.GL_ARRAY_BUFFER, normals.nbytes, normals, GL.GL_STATIC_DRAW)

        # 3. Triangles EBO
        tris = np.ascontiguousarray(mesh.triangles, dtype=np.uint32)
        lvl.num_tri_indices = int(tris.size)
        if tris.size > 0:
            lvl.ebo_triangles = int(GL.glGenBuffers(1))
            GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, lvl.ebo_triangles)
            GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, tris.nbytes, tris, GL.GL_STATIC_DRAW)

        # 4. CAD Boundary Edges EBO
        if len(mesh.edges) > 0:
            edges_flat = np.ascontiguousarray(mesh.edges.reshape(-1, 3), dtype=np.float32)
            unique_verts, inverse_indices = np.unique(edges_flat, axis=0, return_inverse=True)
            unique_verts = np.ascontiguousarray(unique_verts, dtype=np.float32)
            edge_indices = np.ascontiguousarray(inverse_indices, dtype=np.uint32)

            lvl.num_edge_indices = int(edge_indices.size)
            lvl.vbo_edges = int(GL.glGenBuffers(1))
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_edges)
            GL.glBufferData(GL.GL_ARRAY_BUFFER, unique_verts.nbytes, unique_verts, GL.GL_STATIC_DRAW)

            lvl.ebo_edges = int(GL.glGenBuffers(1))
            GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, lvl.ebo_edges)
            GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, edge_indices.nbytes, edge_indices, GL.GL_STATIC_DRAW)
        else:
            lvl.num_edge_indices = 0

        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
        GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, 0)

        # 5. Build VAO for Solid Faces
        try:
            lvl.vao_faces = int(GL.glGenVertexArrays(1))
            GL.glBindVertexArray(lvl.vao_faces)
            GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_vertices)
            GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
            if lvl.vbo_normals:
                GL.glEnableClientState(GL.GL_NORMAL_ARRAY)
                GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_normals)
                GL.glNormalPointer(GL.GL_FLOAT, 0, None)
            if lvl.ebo_triangles:
                GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, lvl.ebo_triangles)
            GL.glBindVertexArray(0)
        except Exception:
            lvl.vao_faces = 0

        # 6. Build VAO for Boundary Edges
        if lvl.num_edge_indices > 0:
            try:
                lvl.vao_edges = int(GL.glGenVertexArrays(1))
                GL.glBindVertexArray(lvl.vao_edges)
                GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
                GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_edges)
                GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
                GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, lvl.ebo_edges)
                GL.glBindVertexArray(0)
            except Exception:
                lvl.vao_edges = 0

    def draw_faces(self, lod_level: int = LOD_HIGH):
        """Renders solid surfaces natively on the GPU for the requested LOD level."""
        lvl = self.lod_levels.get(lod_level) or self.lod_levels.get(LOD_HIGH)
        if not lvl or lvl.num_tri_indices == 0:
            return

        try:
            if lvl.vao_faces:
                GL.glBindVertexArray(lvl.vao_faces)
                GL.glDrawElements(GL.GL_TRIANGLES, lvl.num_tri_indices, GL.GL_UNSIGNED_INT, None)
                GL.glBindVertexArray(0)
                return
        except Exception:
            pass

        # Robust Direct VBO / EBO hardware execution
        if lvl.vbo_vertices and lvl.ebo_triangles:
            GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_vertices)
            GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
            if lvl.vbo_normals:
                GL.glEnableClientState(GL.GL_NORMAL_ARRAY)
                GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_normals)
                GL.glNormalPointer(GL.GL_FLOAT, 0, None)
            GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, lvl.ebo_triangles)
            GL.glDrawElements(GL.GL_TRIANGLES, lvl.num_tri_indices, GL.GL_UNSIGNED_INT, None)
            GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, 0)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
            if lvl.vbo_normals:
                GL.glDisableClientState(GL.GL_NORMAL_ARRAY)
            GL.glDisableClientState(GL.GL_VERTEX_ARRAY)

    def draw_edges(self, lod_level: int = LOD_HIGH):
        """Renders CAD boundary edges natively on the GPU for the requested LOD level."""
        lvl = self.lod_levels.get(lod_level) or self.lod_levels.get(LOD_HIGH)
        if not lvl or lvl.num_edge_indices == 0:
            return

        try:
            if lvl.vao_edges:
                GL.glBindVertexArray(lvl.vao_edges)
                GL.glDrawElements(GL.GL_LINES, lvl.num_edge_indices, GL.GL_UNSIGNED_INT, None)
                GL.glBindVertexArray(0)
                return
        except Exception:
            pass

        # Robust Direct Edge VBO / EBO hardware execution
        if lvl.vbo_edges and lvl.ebo_edges:
            GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, lvl.vbo_edges)
            GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
            GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, lvl.ebo_edges)
            GL.glDrawElements(GL.GL_LINES, lvl.num_edge_indices, GL.GL_UNSIGNED_INT, None)
            GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, 0)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
            GL.glDisableClientState(GL.GL_VERTEX_ARRAY)

    def cleanup(self):
        """Frees all GPU VRAM buffers and VAO handles across all LOD levels."""
        for lvl in self.lod_levels.values():
            vaos = [v for v in (lvl.vao_faces, lvl.vao_edges) if v]
            if vaos:
                try:
                    GL.glDeleteVertexArrays(len(vaos), vaos)
                except Exception:
                    pass

            buffers = [b for b in (lvl.vbo_vertices, lvl.vbo_normals, lvl.ebo_triangles, lvl.vbo_edges, lvl.ebo_edges) if b]
            if buffers:
                try:
                    GL.glDeleteBuffers(len(buffers), buffers)
                except Exception:
                    pass

        self.lod_levels.clear()
