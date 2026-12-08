#include "ScaleCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

void ScaleCommandCLI::ScaleMesh3D(CadMeshCLI^ mesh, float offsetX, float offsetY, float offsetZ,
                                  float baseX, float baseY, float baseZ, float factor)
{
    if (mesh == nullptr || mesh->Vertices == nullptr || mesh->Vertices->Length < 3) return;
    pin_ptr<float> pVerts = &mesh->Vertices[0];
    cad_cmd_scale_3d(pVerts, mesh->Vertices->Length, offsetX, offsetY, offsetZ, baseX, baseY, baseZ, factor);
}

}} // namespace MyCAD::NativeCLI
