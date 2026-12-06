#include "AcDbDatabaseCLI.h"
#include <cmath>
#include <vector>
#include <algorithm>

using namespace System;
using namespace System::Collections::Generic;

namespace MyCAD {
namespace NativeCLI {

    namespace {
        inline Vec3CLI V3(double x, double y, double z)
        {
            return Vec3CLI{ static_cast<float>(x), static_cast<float>(y), static_cast<float>(z) };
        }

        CadMeshCLI^ MakeWireMeshVec(const std::vector<float>& verts, const std::vector<int>& edges)
        {
            auto va = gcnew array<float>(static_cast<int>(verts.size()));
            auto ea = gcnew array<int>(static_cast<int>(edges.size()));
            for (size_t i = 0; i < verts.size(); ++i) va[static_cast<int>(i)] = verts[i];
            for (size_t i = 0; i < edges.size(); ++i) ea[static_cast<int>(i)] = edges[i];
            return AcDbMeshHelperCLI::MakeWireMesh(va, ea);
        }
    }

AcDbDatabaseCLI::AcDbDatabaseCLI()
{
    _nextHandle = 1000;
    _entities = gcnew List<AcDbEntityCLI^>();
    _documentData = gcnew Dictionary<String^, String^>();
    _blocks = gcnew Dictionary<String^, List<AcDbEntityCLI^>^>();
}

Int64 AcDbDatabaseCLI::AddEntity(AcDbEntityCLI^ entity)
{
    if (entity == nullptr) throw gcnew ArgumentNullException("entity");
    if (entity->Handle <= 0) entity->Handle = _nextHandle++;
    _entities->Add(entity);
    return entity->Handle;
}

bool AcDbDatabaseCLI::EraseEntity(Int64 handle)
{
    for (int i = 0; i < _entities->Count; ++i)
    {
        if (_entities[i]->Handle == handle)
        {
            _entities[i]->IsErased = true;
            _entities->RemoveAt(i);
            return true;
        }
    }
    return false;
}

AcDbEntityCLI^ AcDbDatabaseCLI::FindByHandle(Int64 handle)
{
    for each (AcDbEntityCLI^ e in _entities)
    {
        if (e->Handle == handle && !e->IsErased) return e;
    }
    return nullptr;
}

void AcDbDatabaseCLI::DefineBlock(String^ name, IEnumerable<AcDbEntityCLI^>^ entities)
{
    auto list = gcnew List<AcDbEntityCLI^>();
    if (entities != nullptr)
    {
        for each (AcDbEntityCLI^ e in entities) list->Add(e);
    }
    _blocks[name] = list;
}

bool AcDbDatabaseCLI::HasBlock(String^ name) { return _blocks->ContainsKey(name); }

void AcDbDatabaseCLI::Clear()
{
    _entities->Clear();
    _blocks->Clear();
    _documentData->Clear();
}

} // namespace NativeCLI
} // namespace MyCAD
