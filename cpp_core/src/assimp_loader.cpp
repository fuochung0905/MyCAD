#include "gs_view.h"

#include <assimp/Importer.hpp>
#include <assimp/scene.h>
#include <assimp/postprocess.h>

#include <algorithm>
#include <cstdint>
#include <unordered_set>
#include <vector>

extern "C" CAD_API int32_t gs_model_load_assimp(void* model, const char* utf8_path)
{
    if (!model || !utf8_path || !*utf8_path) return -1;

    Assimp::Importer importer;
    const unsigned int flags =
        aiProcess_Triangulate |
        aiProcess_GenSmoothNormals |
        aiProcess_PreTransformVertices |
        aiProcess_JoinIdenticalVertices;

    const aiScene* scene = importer.ReadFile(utf8_path, flags);
    if (!scene || (scene->mFlags & AI_SCENE_FLAGS_INCOMPLETE) || scene->mNumMeshes == 0)
        return 0;

    struct MeshBuf {
        std::vector<Vec3> verts;
        std::vector<Vec3> norms;
        std::vector<TriIndices> tris;
        std::vector<EdgeIndices> edges;
    };

    const uint32_t meshCount = scene->mNumMeshes;
    std::vector<MeshBuf> bufs(meshCount);
    std::vector<GsMeshDesc> descs;
    descs.reserve(meshCount);

    for (uint32_t m = 0; m < meshCount; ++m)
    {
        const aiMesh* am = scene->mMeshes[m];
        if (!am || am->mNumVertices == 0) continue;

        MeshBuf& b = bufs[m];
        b.verts.resize(am->mNumVertices);
        for (uint32_t v = 0; v < am->mNumVertices; ++v)
        {
            const aiVector3D& p = am->mVertices[v];
            b.verts[v] = Vec3(p.x, p.y, p.z);
        }

        if (am->HasNormals())
        {
            b.norms.resize(am->mNumVertices);
            for (uint32_t v = 0; v < am->mNumVertices; ++v)
            {
                const aiVector3D& n = am->mNormals[v];
                b.norms[v] = Vec3(n.x, n.y, n.z);
            }
        }

        std::unordered_set<uint64_t> seenEdges;
        seenEdges.reserve(am->mNumFaces * 3);
        auto addEdge = [&](int32_t a, int32_t c)
        {
            int32_t lo = std::min(a, c), hi = std::max(a, c);
            uint64_t key = (static_cast<uint64_t>(static_cast<uint32_t>(lo)) << 32) |
                           static_cast<uint32_t>(hi);
            if (seenEdges.insert(key).second)
                b.edges.push_back(EdgeIndices{lo, hi});
        };

        b.tris.reserve(am->mNumFaces);
        for (uint32_t f = 0; f < am->mNumFaces; ++f)
        {
            const aiFace& face = am->mFaces[f];
            if (face.mNumIndices == 3)
            {
                int32_t i0 = static_cast<int32_t>(face.mIndices[0]);
                int32_t i1 = static_cast<int32_t>(face.mIndices[1]);
                int32_t i2 = static_cast<int32_t>(face.mIndices[2]);
                b.tris.push_back(TriIndices{i0, i1, i2});
                addEdge(i0, i1);
                addEdge(i1, i2);
                addEdge(i2, i0);
            }
            else if (face.mNumIndices == 2)
            {
                addEdge(static_cast<int32_t>(face.mIndices[0]),
                        static_cast<int32_t>(face.mIndices[1]));
            }
        }

        GsMeshDesc d{};
        d.vertices = b.verts.data();
        d.vert_count = static_cast<int32_t>(b.verts.size());
        d.normals = b.norms.empty() ? nullptr : b.norms.data();
        d.triangles = b.tris.empty() ? nullptr : b.tris.data();
        d.tri_count = static_cast<int32_t>(b.tris.size());
        d.edges = b.edges.empty() ? nullptr : b.edges.data();
        d.edge_count = static_cast<int32_t>(b.edges.size());
        descs.push_back(d);
    }

    if (descs.empty()) return 0;

    std::vector<int32_t> indices(descs.size(), -1);
    gs_model_add_meshes_batch(model, descs.data(), static_cast<int32_t>(descs.size()), indices.data());
    int32_t added = 0;
    for (int32_t idx : indices) if (idx >= 0) ++added;
    return added;
}
