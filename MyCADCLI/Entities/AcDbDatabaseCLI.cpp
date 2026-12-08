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

AcDbTransactionCLI::AcDbTransactionCLI(AcDbDatabaseCLI^ db)
{
    _db = db;
    _startCount = db != nullptr ? db->Entities->Count : 0;
    _committed = false;
    _disposed = false;
}

void AcDbTransactionCLI::Commit() { _committed = true; }

void AcDbTransactionCLI::Abort()
{
    if (!_committed && _db != nullptr)
        _db->RollbackEntitiesToCount(_startCount);
    _committed = true;
}

AcDbTransactionCLI::~AcDbTransactionCLI()
{
    if (_disposed) return;
    _disposed = true;
    if (!_committed) Abort();
}

AcDbDatabaseCLI::AcDbDatabaseCLI()
{
    _nextHandle = 1000;
    _entities = gcnew List<AcDbEntityCLI^>();
    _documentData = gcnew Dictionary<String^, String^>();
    _blocks = gcnew Dictionary<String^, List<AcDbEntityCLI^>^>();
    _sysVars = gcnew Dictionary<String^, Object^>(StringComparer::OrdinalIgnoreCase);

    _layerTable = gcnew AcDbLayerTableCLI();
    _blockTable = gcnew AcDbBlockTableCLI();
    _linetypeTable = gcnew AcDbLinetypeTableCLI();
    _textStyleTable = gcnew AcDbTextStyleTableCLI();
    _dimStyleTable = gcnew AcDbDimStyleTableCLI();
    _viewTable = gcnew AcDbViewTableCLI();
    _viewportTable = gcnew AcDbViewportTableCLI();
    _ucsTable = gcnew AcDbUcsTableCLI();
    _regAppTable = gcnew AcDbRegAppTableCLI();

    _nod = gcnew AcDbDictionaryCLI();
    _nod->SetAt("ACAD_GROUP", gcnew AcDbDictionaryCLI());
    auto layouts = gcnew AcDbDictionaryCLI();
    layouts->SetAt("Model", gcnew AcDbLayoutCLI("Model", 0));
    layouts->SetAt("Layout1", gcnew AcDbLayoutCLI("Layout1", 1));
    layouts->SetAt("Layout2", gcnew AcDbLayoutCLI("Layout2", 2));
    _nod->SetAt("ACAD_LAYOUT", layouts);
    _nod->SetAt("ACAD_VISUALSTYLE", gcnew AcDbDictionaryCLI());
    _nod->SetAt("ACAD_PLOTSETTINGS", gcnew AcDbDictionaryCLI());
    _nod->SetAt("ACAD_TABLESTYLE", gcnew AcDbDictionaryCLI());
    _nod->SetAt("ACAD_MLEADERSTYLE", gcnew AcDbDictionaryCLI());
    _nod->SetAt("ACAD_MATERIAL", gcnew AcDbDictionaryCLI());
    _nod->SetAt("ACAD_SCALELIST", gcnew AcDbDictionaryCLI());

    _sysVars["CLAYER"] = "0";
    _sysVars["CECOLOR"] = "BYLAYER";
    _sysVars["CELTYPE"] = "BYLAYER";
    _sysVars["OSMODE"] = 4133;
    _sysVars["ORTHOMODE"] = 0;
    _sysVars["GRIDMODE"] = 1;
    _sysVars["SNAPMODE"] = 0;
    _sysVars["PICKADD"] = 2;
    _sysVars["LTSCALE"] = 1.0;
}

String^ AcDbDatabaseCLI::Clayer::get()
{
    Object^ v = GetSysVar("CLAYER");
    return v != nullptr ? v->ToString() : "0";
}

void AcDbDatabaseCLI::Clayer::set(String^ value)
{
    if (!String::IsNullOrEmpty(value) && _layerTable->Has(value))
        SetSysVar("CLAYER", value);
}

Object^ AcDbDatabaseCLI::GetSysVar(String^ name)
{
    Object^ val = nullptr;
    if (!String::IsNullOrEmpty(name)) _sysVars->TryGetValue(name, val);
    return val;
}

void AcDbDatabaseCLI::SetSysVar(String^ name, Object^ value)
{
    if (!String::IsNullOrEmpty(name)) _sysVars[name] = value;
}

AcDbTransactionCLI^ AcDbDatabaseCLI::StartTransaction()
{
    return gcnew AcDbTransactionCLI(this);
}

void AcDbDatabaseCLI::RollbackEntitiesToCount(int count)
{
    while (_entities->Count > count && _entities->Count > 0)
        _entities->RemoveAt(_entities->Count - 1);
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
    auto btr = gcnew AcDbBlockTableRecordCLI(name);
    if (entities != nullptr)
    {
        for each (AcDbEntityCLI^ e in entities)
        {
            list->Add(e);
            btr->Entities->Add(e);
        }
    }
    _blocks[name] = list;
    _blockTable->Add(btr);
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
