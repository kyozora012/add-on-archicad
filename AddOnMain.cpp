// Titik masuk add-on. Pola mengikuti contoh resmi DevKit Examples/AddOnCommandTest:
// add-on dimuat awal (APIAddon_Preload) agar perintah JSON terdaftar sejak ArchiCAD dibuka.
#include "APIEnvir.h"
#include "ACAPinc.h"

#include "ResourceIds.hpp"
#include "Commands.hpp"

API_AddonType CheckEnvironment (API_EnvirParams* envir)
{
	RSGetIndString (&envir->addOnInfo.name,        ID_ADDON_INFO, 1, ACAPI_GetOwnResModule ());
	RSGetIndString (&envir->addOnInfo.description, ID_ADDON_INFO, 2, ACAPI_GetOwnResModule ());
	return APIAddon_Preload;
}

GSErrCode RegisterInterface (void)
{
	return NoError;
}

GSErrCode Initialize (void)
{
	GSErrCode err = ACAPI_AddOnAddOnCommunication_InstallAddOnCommandHandler (GS::NewOwned<ArchiStruktur::PingCommand> ());
	if (err != NoError) {
		ACAPI_WriteReport ("ArchiStruktur: gagal mendaftarkan perintah Ping (err %d)", false, static_cast<int> (err));
		return err;
	}
	err = ACAPI_AddOnAddOnCommunication_InstallAddOnCommandHandler (GS::NewOwned<ArchiStruktur::GetAnalyticalModelCommand> ());
	if (err != NoError) {
		ACAPI_WriteReport ("ArchiStruktur: gagal mendaftarkan perintah GetAnalyticalModel (err %d)", false, static_cast<int> (err));
	}
	return err;
}

GSErrCode FreeData (void)
{
	return NoError;
}
