#include "RotateCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

void RotateCommandCLI::RotateMeshXY(CadMeshCLI^ mesh, float offsetX, float offsetY, float baseX, float baseY, double angleDeg)
{
    if (mesh == nullptr || mesh->Vertices == nullptr || mesh->Vertices->Length < 3) return;
    pin_ptr<float> pVerts = &mesh->Vertices[0];
    cad_cmd_rotate_2d(pVerts, mesh->Vertices->Length, offsetX, offsetY, baseX, baseY, angleDeg);
}

}} // namespace MyCAD::NativeCLI
