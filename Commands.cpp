// Implementasi perintah JSON ArchiStruktur.
//
// Semua nama fungsi, struktur, medan dan nilai enum di berkas ini sudah dicocokkan dengan
// header API DevKit Archicad 30 (build 3000):
//   Support/Modules/AnalyticalModelAPI/ACAPI_Analytical.hpp
//   Support/Modules/AnalyticalModelAPI/APIdefs_AnalyticalModel.h
//   Support/Modules/AnalyticalModelAPI/APIdefs_AnalyticalElements.h
// dan dengan contoh resmi Examples/StructuralAnalyticalModel_Test (cara mengambil daftar
// perletakan dan beban lewat ACAPI_Element_GetElemList). Untuk versi lain, cocokkan ulang.
//
// Aturan: hanya MEMBACA. Tidak ada rumus desain. Nilai dikirim dalam satuan internal ArchiCAD.
#include "Commands.hpp"

#include "ObjectState.hpp"
#include "HashSet.hpp"
#include "ACAPI_Analytical.hpp"

#if !defined (ServerMainVers_2700)
	#error "ArchiStruktur Analisa membutuhkan API DevKit Archicad 27 atau lebih baru."
#endif

namespace ArchiStruktur {

namespace {

// ---------------------------------------------------------------- konversi kecil

GS::UniString GuidStr (const API_Guid& guid)
{
	return APIGuidToString (guid);
}

GS::ObjectState Xyz (const API_Coord3D& c)
{
	return GS::ObjectState ("x", c.x, "y", c.y, "z", c.z);
}

GS::ObjectState ErrorResponse (GSErrCode code, const GS::UniString& message)
{
	GS::ObjectState error;
	error.Add ("code", static_cast<Int32> (code));
	error.Add ("message", message);
	return GS::ObjectState ("error", error);
}

const char* MemberTypeName (API_AnalyticalMemberType t)
{
	switch (t) {
		case API_AnalyticalMemberType::Beam:	return "Beam";
		case API_AnalyticalMemberType::Column:	return "Column";
		case API_AnalyticalMemberType::Roof:	return "Roof";
		case API_AnalyticalMemberType::Slab:	return "Slab";
		case API_AnalyticalMemberType::Wall:	return "Wall";
		default:								return "Unknown";
	}
}

const char* CurveTypeName (API_AnalyticalCurveType t)
{
	switch (t) {
		case API_AnalyticalCurve_LineType:		return "Line";
		case API_AnalyticalCurve_ArcType:		return "Arc";
		case API_AnalyticalCurve_SplineType:	return "Spline";
		case API_AnalyticalCurve_BezierType:	return "Bezier";
		case API_AnalyticalCurve_EllipseType:	return "Ellipse";
		default:								return "Unknown";
	}
}

const char* CrossSectionTypeName (API_AnalyticalCrossSectionType t)
{
	switch (t) {
		case API_CrossSection_Rectangle:	return "Rectangle";
		case API_CrossSection_Circle:		return "Circle";
		case API_CrossSection_Attribute:	return "Attribute";
		case API_CrossSection_Custom:		return "Custom";
		default:							return "Unknown";
	}
}

const char* FEMType1DName (API_Analytical1DFEMType t)
{
	switch (t) {
		case API_Analytical1DFEM_Standard:			return "Standard";
		case API_Analytical1DFEM_AxialForceOnly:	return "AxialForceOnly";
		case API_Analytical1DFEM_CompressionOnly:	return "CompressionOnly";
		case API_Analytical1DFEM_TensionOnly:		return "TensionOnly";
		default:									return "Unknown";
	}
}

const char* RigidityName (API_AnalyticalRigidityType t)
{
	switch (t) {
		case API_FreeType:					return "Free";
		case API_RigidType:					return "Rigid";
		case API_CustomType:				return "Custom";
		case API_RigidCompressionOnlyType:	return "RigidCompressionOnly";
		case API_RigidTensionOnlyType:		return "RigidTensionOnly";
		case API_CustomCompressionOnlyType:	return "CustomCompressionOnly";
		case API_CustomTensionOnlyType:		return "CustomTensionOnly";
		default:							return "Unknown";
	}
}

const char* SupportTypeName (API_AnalyticalSupport_SupportType t)
{
	switch (t) {
		case API_SimplePoint:	return "Point";
		case API_SingleLine:	return "Line";
		case API_Surface:		return "Surface";
		default:				return "Unknown";
	}
}

const char* CoordSysName (API_AnalyticalCoordSysDirection t)
{
	switch (t) {
		case API_Global:	return "Global";
		case API_Local:		return "Local";
		default:			return "Unknown";
	}
}

const char* ForceTypeName (API_AnalyticalLoad_LoadForceType t)
{
	switch (t) {
		case API_Force:		return "Force";
		case API_Moment:	return "Moment";
		default:			return "Unknown";
	}
}

const char* DistributionName (API_AnalyticalLoad_LoadDistributionType t)
{
	switch (t) {
		case API_Uniform:	return "Uniform";
		case API_Trapezoid:	return "Trapezoid";
		default:			return "Unknown";
	}
}

const char* PartRefTypeName (API_AnalyticalMemberPartRefType t)
{
	switch (t) {
		case API_AMPartRef_BegVertex:		return "BegVertex";
		case API_AMPartRef_EndVertex:		return "EndVertex";
		case API_AMPartRef_CustomVertex:	return "CustomVertex";
		case API_AMPartRef_Edge:			return "Edge";
		case API_AMPartRef_RatioEdge:		return "RatioEdge";
		case API_AMPartRef_Surface:			return "Surface";
		case API_AMPartRef_CustomSurface:	return "CustomSurface";
		case API_AMPartRef_CustomEdge:		return "CustomEdge";
		default:							return "Unknown";
	}
}

const char* ActionTypeName (API_AnalyticalLoadCaseActionType t)
{
	switch (t) {
		case API_AnalyticalLoadCase_PermanentAction:	return "Permanent";
		case API_AnalyticalLoadCase_VariableAction:		return "Variable";
		case API_AnalyticalLoadCase_AccidentalAction:	return "Accidental";
		default:										return "Unknown";
	}
}

const char* LoadCaseLoadTypeName (API_AnalyticalLoadCaseLoadType t)
{
	switch (t) {
		case API_AnalyticalLoadCase_SelfWeightLoad:		return "SelfWeight";
		case API_AnalyticalLoadCase_PrestressLoad:		return "Prestress";
		case API_AnalyticalLoadCase_DynamicLoad:		return "Dynamic";
		case API_AnalyticalLoadCase_StaticLoad:			return "Static";
		case API_AnalyticalLoadCase_TemperatureLoad:	return "Temperature";
		case API_AnalyticalLoadCase_WindLoad:			return "Wind";
		case API_AnalyticalLoadCase_SnowLoad:			return "Snow";
		case API_AnalyticalLoadCase_MaintenanceLoad:	return "Maintenance";
		case API_AnalyticalLoadCase_FireLoad:			return "Fire";
		case API_AnalyticalLoadCase_MovingLoad:			return "Moving";
		case API_AnalyticalLoadCase_SeismicLoad:		return "Seismic";
		case API_AnalyticalLoadCase_StandardLoad:		return "Standard";
		case API_AnalyticalLoadCase_OthersLoad:			return "Others";
		default:										return "Unknown";
	}
}

const char* LoadGroupTypeName (API_AnalyticalLoadGroupType t)
{
	switch (t) {
		case API_AnalyticalLoadGroup_PermanentLoad:		return "Permanent";
		case API_AnalyticalLoadGroup_VariableLoad:		return "Variable";
		case API_AnalyticalLoadGroup_AccidentalLoad:	return "Accidental";
		case API_AnalyticalLoadGroup_SeismicLoad:		return "Seismic";
		case API_AnalyticalLoadGroup_MovingLoad:		return "Moving";
		case API_AnalyticalLoadGroup_TensioningLoad:	return "Tensioning";
		case API_AnalyticalLoadGroup_FireLoad:			return "Fire";
		default:										return "Unknown";
	}
}

const char* CombinationCategoryName (API_AnalyticalLoadCombinationCategory t)
{
	switch (t) {
		case API_AnalyticalLoadCombination_ULS:			return "ULS";
		case API_AnalyticalLoadCombination_SLS:			return "SLS";
		case API_AnalyticalLoadCombination_ALS:			return "ALS";
		case API_AnalyticalLoadCombination_ANS:			return "ANS";
		case API_AnalyticalLoadCombination_NotDefined:	return "NotDefined";
		default:										return "Unknown";
	}
}

GS::ObjectState PartRef (const API_AnalyticalMemberPartRef& r)
{
	GS::ObjectState os;
	os.Add ("memberElemGuid", GuidStr (r.elemGuid));
	os.Add ("partRefType", PartRefTypeName (r.partRefType));
	os.Add ("contourIdx", static_cast<Int32> (r.partId.contourIdx));
	os.Add ("edgeOrVertexIdx", static_cast<Int32> (r.partId.edgeOrVertexIdx));
	if (r.partRefType == API_AMPartRef_RatioEdge) {
		os.Add ("ratioStart", r.ratioEdgeData.ratioStart);
		os.Add ("ratioEnd", r.ratioEdgeData.ratioEnd);
	}
	if (r.partRefType == API_AMPartRef_CustomVertex) {
		os.Add ("customVertex", Xyz (r.customVertexData.customVertexCoord));
	}
	return os;
}

GS::UniString BuildingMaterialName (const API_AttributeIndex& index)
{
	GS::UniString name;
	API_Attribute attrib {};
	attrib.header.typeID = API_BuildingMaterialID;
	attrib.header.index = index;
	attrib.header.uniStringNamePtr = &name;
	if (ACAPI_Attribute_Get (&attrib) != NoError) {
		return GS::UniString ();
	}
	return name;
}

GS::ObjectState CrossSection (const API_AnalyticalCrossSection& cs)
{
	GS::ObjectState os;
	os.Add ("type", CrossSectionTypeName (cs.crossSectionType));
	os.Add ("width", cs.width);
	os.Add ("height", cs.height);
	os.Add ("veneerThickness", cs.veneerThickness);
	os.Add ("profileAttrIndex", cs.profileAttrIndex.ToUniString ());
	GS::Array<GS::ObjectState> materials;
	for (const API_AttributeIndex& idx : cs.materialAttrIndices) {
		materials.Push (GS::ObjectState ("attrIndex", idx.ToUniString (), "name", BuildingMaterialName (idx)));
	}
	os.Add ("materials", materials);
	return os;
}

void AddNode (GS::HashSet<UInt32>& seen, GS::Array<API_AnalyticalNode>& nodes, const API_AnalyticalNode& n)
{
	if (!seen.Contains (n.nodeId)) {
		seen.Add (n.nodeId);
		nodes.Push (n);
	}
}

GS::UniString Msg (const char* before, const API_Guid& guid, const char* after, const char* extra = "")
{
	GS::UniString s (before);
	s += GuidStr (guid);
	s += GS::UniString (after);
	s += GS::UniString (extra);
	return s;
}

GS::ObjectState ServerInfo ()
{
	API_ServerApplicationInfo info {};
	ACAPI_GetReleaseNumber (&info);
	return GS::ObjectState (
		"mainVersion", static_cast<Int32> (info.mainVersion),
		"releaseVersion", static_cast<Int32> (info.releaseVersion),
		"buildNumber", static_cast<Int32> (info.buildNum),
		"language", info.language);
}

GS::UniString ProjectName ()
{
	API_ProjectInfo projectInfo;
	if (ACAPI_ProjectOperation_Project (&projectInfo) != NoError) {
		return GS::UniString ();
	}
	if (projectInfo.untitled || projectInfo.projectName == nullptr) {
		return GS::UniString ();
	}
	return *projectInfo.projectName;
}

} // namespace

// ---------------------------------------------------------------- Ping

GS::ObjectState PingCommand::Execute (const GS::ObjectState& /*parameters*/, GS::ProcessControl& /*processControl*/) const
{
	GS::ObjectState response;
	response.Add ("addOnName", ADDON_NAME);
	response.Add ("addOnVersion", ADDON_VERSION);
	response.Add ("archicad", ServerInfo ());
	response.Add ("projectName", ProjectName ());
	return response;
}

// ---------------------------------------------------------------- GetAnalyticalModel

GS::ObjectState GetAnalyticalModelCommand::Execute (const GS::ObjectState& parameters, GS::ProcessControl& /*processControl*/) const
{
	GS::Array<GS::UniString> warnings;

	// 1. Model analitik: dari GUID variasi model (opsional), atau model untuk tampilan aktif.
	API_Guid amGuid = APINULLGuid;
	GS::UniString variationGuidStr;
	if (parameters.Get ("modelVariationGuid", variationGuidStr) && !variationGuidStr.IsEmpty ()) {
		API_AnalyticalModelVariation variation {};
		variation.amVariationGuid = APIGuidFromString (variationGuidStr.ToCStr ().Get ());
		const GSErrCode err = ACAPI_Analytical_GetAnalyticalModel (variation, amGuid);
		if (err != NoError) {
			return ErrorResponse (err, "Gagal mengambil Analytical Model untuk modelVariationGuid yang diberikan.");
		}
	} else {
		const GSErrCode err = ACAPI_Analytical_GetCurrentAnalyticalModel (amGuid);
		if (err != NoError) {
			return ErrorResponse (err, "Gagal mengambil Analytical Model tampilan aktif. Pastikan Analytical Model sudah dibuat.");
		}
	}

	API_AnalyticalModelVariation usedVariation {};
	const bool hasVariation = (ACAPI_Analytical_GetAnalyticalModelVariation (amGuid, usedVariation) == NoError);

	// 2. Anggota batang (balok, kolom).
	GS::Array<API_Guid> curveElements;
	GSErrCode err = ACAPI_Analytical_GetCurveElements (amGuid, curveElements);
	if (err != NoError) {
		return ErrorResponse (err, "Gagal mengambil daftar elemen batang analitik.");
	}

	GS::HashSet<UInt32> seenNodeIds;
	GS::Array<API_AnalyticalNode> nodes;
	GS::Array<GS::ObjectState> members;
	GS::Array<GS::ObjectState> releases;

	for (const API_Guid& elemGuid : curveElements) {
		API_AnalyticalCurveMember cm;
		err = ACAPI_Analytical_GetCurveMember (amGuid, elemGuid, cm);
		if (err != NoError) {
			warnings.Push (Msg ("Anggota ", elemGuid, " dilewati: GetCurveMember gagal."));
			continue;
		}

		AddNode (seenNodeIds, nodes, cm.curve.begNode);
		AddNode (seenNodeIds, nodes, cm.curve.endNode);
		GS::Array<Int32> internalNodeIds;
		for (const API_AnalyticalNode& n : cm.internalNodes) {
			AddNode (seenNodeIds, nodes, n);
			internalNodeIds.Push (static_cast<Int32> (n.nodeId));
		}

		GS::ObjectState m;
		m.Add ("elemGuid", GuidStr (cm.elemGuid));
		m.Add ("memberType", MemberTypeName (cm.analyticalMemberType));
		m.Add ("curveType", CurveTypeName (cm.curve.type));
		m.Add ("begNodeId", static_cast<Int32> (cm.curve.begNode.nodeId));
		m.Add ("endNodeId", static_cast<Int32> (cm.curve.endNode.nodeId));
		m.Add ("internalNodeIds", internalNodeIds);
		m.Add ("midCoordCount", static_cast<Int32> (cm.curve.midCoords.GetSize ()));
		m.Add ("crossSection", CrossSection (cm.crossSection));
		m.Add ("varyingSegmentCount", static_cast<Int32> (cm.varyingSegmentList.GetSize ()));
		m.Add ("rotationAngle", cm.rotationAngle);
		m.Add ("ey", cm.ey);
		m.Add ("ez", cm.ez);
		m.Add ("eyVector", Xyz (cm.eyVector));
		m.Add ("ezVector", Xyz (cm.ezVector));
		m.Add ("femType", FEMType1DName (cm.FEMType));
		members.Push (m);

		if (cm.curve.type != API_AnalyticalCurve_LineType) {
			warnings.Push (Msg ("Anggota ", elemGuid, " tidak lurus; ", CurveTypeName (cm.curve.type)));
		}
		if (cm.varyingSegmentList.GetSize () > 1) {
			warnings.Push (Msg ("Anggota ", elemGuid, " bersegmen/berubah penampang; hanya penampang utama yang diekspor."));
		}

		API_AnalyticalReleaseType release;
		if (ACAPI_Analytical_GetAnalyticalRelease (amGuid, elemGuid, release) == NoError) {
			for (const API_AnalyticalReleaseDescription& d : release.releaseDescriptions) {
				GS::ObjectState r;
				r.Add ("memberElemGuid", GuidStr (elemGuid));
				r.Add ("partRef", PartRef (d.amPartRef));
				r.Add ("ux", RigidityName (d.ux));	r.Add ("stiffnessX", d.stiffnessX);
				r.Add ("uy", RigidityName (d.uy));	r.Add ("stiffnessY", d.stiffnessY);
				r.Add ("uz", RigidityName (d.uz));	r.Add ("stiffnessZ", d.stiffnessZ);
				r.Add ("fix", RigidityName (d.fix));	r.Add ("stiffnessFix", d.stiffnessFix);
				r.Add ("fiy", RigidityName (d.fiy));	r.Add ("stiffnessFiy", d.stiffnessFiy);
				r.Add ("fiz", RigidityName (d.fiz));	r.Add ("stiffnessFiz", d.stiffnessFiz);
				releases.Push (r);
			}
		}
	}

	GS::Array<GS::ObjectState> nodeList;
	for (const API_AnalyticalNode& node : nodes) {
		GS::ObjectState n ("nodeId", static_cast<Int32> (node.nodeId));
		n.Add ("coord", Xyz (node.coord));
		nodeList.Push (n);
	}

	// 3. Perletakan.
	GS::Array<GS::ObjectState> supports;
	{
		GS::Array<API_Guid> supportElems;
		ACAPI_Element_GetElemList (API_AnalyticalSupportID, &supportElems);
		for (const API_Guid& g : supportElems) {
			API_Element element {};
			element.header.guid = g;
			if (ACAPI_Element_Get (&element) != NoError) { warnings.Push (Msg ("Perletakan ", g, " gagal dibaca.")); continue; }
			API_AnalyticalSupportType s {};
			if (ACAPI_Analytical_GetSupportFromElement (element, s) != NoError) { warnings.Push (Msg ("Perletakan ", g, " gagal dibaca.")); continue; }
			API_AnalyticalSupportGeometry geom;
			const bool hasGeom = (ACAPI_Analytical_GetAnalyticalSupportGeometry (amGuid, g, geom) == NoError);

			const API_AnalyticalSupport_SupportValues& v = s.supportSettings.supportValues;
			GS::ObjectState vals;
			vals.Add ("xType", RigidityName (v.xType));		vals.Add ("xValue", v.xValue);
			vals.Add ("yType", RigidityName (v.yType));		vals.Add ("yValue", v.yValue);
			vals.Add ("zType", RigidityName (v.zType));		vals.Add ("zValue", v.zValue);
			vals.Add ("rxType", RigidityName (v.rxType));	vals.Add ("rxValue", v.rxValue);
			vals.Add ("ryType", RigidityName (v.ryType));	vals.Add ("ryValue", v.ryValue);
			vals.Add ("rzType", RigidityName (v.rzType));	vals.Add ("rzValue", v.rzValue);

			GS::ObjectState os;
			os.Add ("elemGuid", GuidStr (g));
			os.Add ("supportType", SupportTypeName (s.supportSettings.supportType));
			os.Add ("coordinateSystem", CoordSysName (s.supportSettings.coordinateSystem));
			os.Add ("values", vals);
			os.Add ("partRef", PartRef (s.supportedMemberPartRef));
			GS::Array<GS::ObjectState> coords;
			if (hasGeom) {
				for (const API_Coord3D& c : geom.coordinates) {
					coords.Push (Xyz (c));
				}
			}
			os.Add ("coordinates", coords);
			supports.Push (os);
		}
	}

	// 4. Beban titik dan beban garis. Beban bidang dicatat sebagai peringatan (belum didukung).
	GS::Array<GS::ObjectState> pointLoads;
	{
		GS::Array<API_Guid> elems;
		ACAPI_Element_GetElemList (API_AnalyticalPointLoadID, &elems);
		for (const API_Guid& g : elems) {
			API_Element element {};
			element.header.guid = g;
			if (ACAPI_Element_Get (&element) != NoError) { warnings.Push (Msg ("Beban titik ", g, " gagal dibaca.")); continue; }
			API_AnalyticalPointLoadType pl {};
			if (ACAPI_Analytical_GetPointLoadFromElement (element, pl) != NoError) { warnings.Push (Msg ("Beban titik ", g, " gagal dibaca.")); continue; }
			const API_AnalyticalPointLoad_Settings& st = pl.analyticalPointLoadSettings;
			GS::ObjectState os;
			os.Add ("elemGuid", GuidStr (g));
			os.Add ("loadCaseGuid", GuidStr (st.loadCaseId));
			os.Add ("forceType", ForceTypeName (st.loadForceType));
			os.Add ("coordinateSystem", CoordSysName (st.coordinateSystemType));
			os.Add ("value", GS::ObjectState ("x", st.xValue, "y", st.yValue, "z", st.zValue));
			os.Add ("partRef", PartRef (pl.loadedMemberPartRef));
			API_AnalyticalPointLoadGeometry geom {};
			if (ACAPI_Analytical_GetAnalyticalPointLoadGeometry (amGuid, g, geom) == NoError) {
				os.Add ("coordinate", Xyz (geom.coordinate));
			}
			pointLoads.Push (os);
		}
	}

	GS::Array<GS::ObjectState> edgeLoads;
	{
		GS::Array<API_Guid> elems;
		ACAPI_Element_GetElemList (API_AnalyticalEdgeLoadID, &elems);
		for (const API_Guid& g : elems) {
			API_Element element {};
			element.header.guid = g;
			if (ACAPI_Element_Get (&element) != NoError) { warnings.Push (Msg ("Beban garis ", g, " gagal dibaca.")); continue; }
			API_AnalyticalEdgeLoadType el {};
			if (ACAPI_Analytical_GetEdgeLoadFromElement (element, el) != NoError) { warnings.Push (Msg ("Beban garis ", g, " gagal dibaca.")); continue; }
			const API_AnalyticalEdgeLoad_Settings& st = el.analyticalEdgeLoadSettings;
			GS::ObjectState os;
			os.Add ("elemGuid", GuidStr (g));
			os.Add ("loadCaseGuid", GuidStr (st.loadCaseId));
			os.Add ("forceType", ForceTypeName (st.loadForceType));
			os.Add ("distribution", DistributionName (st.loadDistributionType));
			os.Add ("coordinateSystem", CoordSysName (st.coordinateSystemType));
			os.Add ("startValue", Xyz (st.startValue));
			os.Add ("endValue", Xyz (st.endValue));
			os.Add ("partRef", PartRef (el.loadedMemberPartRef));
			if (el.loadedMemberPartRef.partRefType == API_AMPartRef_CustomEdge) {
				warnings.Push (Msg ("Beban garis ", g, " memakai CustomEdge; posisi bebas belum didukung mesin."));
			}
			edgeLoads.Push (os);
		}
	}

	GS::ObjectState skipped;
	{
		GS::Array<API_Guid> surfaceElems, surfaceLoads, links;
		ACAPI_Analytical_GetSurfaceElements (amGuid, surfaceElems);
		ACAPI_Element_GetElemList (API_AnalyticalSurfaceLoadID, &surfaceLoads);
		ACAPI_Element_GetElemList (API_AnalyticalLinkID, &links);
		skipped.Add ("surfaceMembers", static_cast<Int32> (surfaceElems.GetSize ()));
		skipped.Add ("surfaceLoads", static_cast<Int32> (surfaceLoads.GetSize ()));
		skipped.Add ("links", static_cast<Int32> (links.GetSize ()));
	}

	// 5. Load group, load case, kombinasi.
	GS::Array<GS::ObjectState> loadGroups;
	{
		GS::Array<API_Guid> guids;
		ACAPI_Analytical_GetAnalyticalLoadGroups (guids);
		for (const API_Guid& g : guids) {
			API_AnalyticalLoadGroup lg;
			if (ACAPI_Analytical_GetAnalyticalLoadGroup (g, lg) != NoError) { continue; }
			GS::ObjectState os;
			os.Add ("guid", GuidStr (lg.guid));
			os.Add ("name", lg.name);
			os.Add ("groupType", LoadGroupTypeName (lg.groupType));
			loadGroups.Push (os);
		}
	}

	GS::Array<GS::ObjectState> loadCases;
	{
		GS::Array<API_Guid> guids;
		ACAPI_Analytical_GetAllAnalyticalLoadCases (guids);
		for (const API_Guid& g : guids) {
			API_AnalyticalLoadCase lc;
			if (ACAPI_Analytical_GetAnalyticalLoadCase (g, lc) != NoError) { continue; }
			GS::ObjectState os;
			os.Add ("guid", GuidStr (lc.loadCaseGuid));
			os.Add ("name", lc.name);
			os.Add ("description", lc.description);
			os.Add ("actionType", ActionTypeName (lc.actionType));
			os.Add ("loadType", LoadCaseLoadTypeName (lc.loadType));
			os.Add ("loadGroupGuid", GuidStr (lc.loadGroupGuid));
			loadCases.Push (os);
		}
	}

	GS::Array<GS::ObjectState> combinations;
	{
		GS::Array<API_Guid> guids;
		ACAPI_Analytical_GetAnalyticalLoadCombinations (guids);
		for (const API_Guid& g : guids) {
			API_AnalyticalLoadCombination lc;
			if (ACAPI_Analytical_GetAnalyticalLoadCombination (g, lc) != NoError) { continue; }
			GS::Array<GS::ObjectState> factors;
			for (const API_AnalyticalLoadFactor& f : lc.loadFactors) {
				GS::ObjectState fo;
				fo.Add ("loadCaseGuid", GuidStr (f.loadCaseGuid));
				if (f.factor.HasValue ()) {
					fo.Add ("factor", f.factor.Get ());
				}
				fo.Add ("multiplier", f.multiplier);
				factors.Push (fo);
			}
			GS::ObjectState os;
			os.Add ("guid", GuidStr (lc.guid));
			os.Add ("name", lc.name);
			os.Add ("description", lc.description);
			os.Add ("category", CombinationCategoryName (lc.category));
			os.Add ("loadFactors", factors);
			combinations.Push (os);
		}
	}

	// 6. Rakit respons.
	GS::ObjectState units;
	units.Add ("note", "Nilai mentah dalam satuan internal ArchiCAD. Satuan BELUM diverifikasi oleh add-on; bridge/ memakai bridge/units.yaml yang wajib diverifikasi dengan model uji.");

	GS::ObjectState response;
	response.Add ("format", "archi-struktur/analytical-raw");
	response.Add ("formatVersion", static_cast<Int32> (1));
	response.Add ("addOnName", ADDON_NAME);
	response.Add ("addOnVersion", ADDON_VERSION);
	response.Add ("archicad", ServerInfo ());
	response.Add ("projectName", ProjectName ());
	response.Add ("analyticalModelGuid", GuidStr (amGuid));
	if (hasVariation) {
		response.Add ("modelVariationGuid", GuidStr (usedVariation.amVariationGuid));
	}
	response.Add ("units", units);
	response.Add ("nodes", nodeList);
	response.Add ("members", members);
	response.Add ("releases", releases);
	response.Add ("supports", supports);
	response.Add ("pointLoads", pointLoads);
	response.Add ("edgeLoads", edgeLoads);
	response.Add ("loadGroups", loadGroups);
	response.Add ("loadCases", loadCases);
	response.Add ("loadCombinations", combinations);
	response.Add ("skipped", skipped);
	response.Add ("warnings", warnings);
	return response;
}

} // namespace ArchiStruktur
