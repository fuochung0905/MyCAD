#include "MirrorCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

array<float>^ MirrorCommandCLI::MirrorVerticesXY(array<float>^ srcVertices, float offsetX, float offsetY,
                                                 float p1X, float p1Y, float p2X, float p2Y)
{
    if (srcVertices == nullptr || srcVertices->Length < 3) return nullptr;
    auto dst = gcnew array<float>(srcVertices->Length);
    pin_ptr<float> pSrc = &srcVertices[0];
    pin_ptr<float> pDst = &dst[0];
    if (!cad_cmd_mirror_2d(pSrc, pDst, srcVertices->Length, offsetX, offsetY, p1X, p1Y, p2X, p2Y))
        return nullptr;
    return dst;
}

}} // namespace MyCAD::NativeCLI
