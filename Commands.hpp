// Perintah JSON add-on ArchiStruktur Analisa.
// Pola kelas mengikuti contoh resmi DevKit Examples/AddOnCommandTest (API_AddOnCommand).
// Add-on ini TIDAK berisi rumus desain dan TIDAK mengubah model ArchiCAD.
#ifndef ARCHISTRUKTUR_COMMANDS_HPP
#define ARCHISTRUKTUR_COMMANDS_HPP

#pragma once

#include "APIEnvir.h"
#include "ACAPinc.h"

namespace ArchiStruktur {

constexpr const char* CommandNamespace = "ArchiStruktur";

class CommandBase : public API_AddOnCommand {
public:
	virtual GS::String							GetNamespace () const override				{ return CommandNamespace; }
	virtual GS::Optional<GS::UniString>			GetSchemaDefinitions () const override		{ return {}; }
	virtual GS::Optional<GS::UniString>			GetInputParametersSchema () const override	{ return {}; }
	// Skema respons sengaja kosong: bila diisi, respons galat {"error": ...} akan ditolak
	// ArchiCAD dan pesan galatnya hilang. Skema keluaran didokumentasikan di README.
	virtual GS::Optional<GS::UniString>			GetResponseSchema () const override			{ return {}; }
	virtual API_AddOnCommandExecutionPolicy		GetExecutionPolicy () const override		{ return API_AddOnCommandExecutionPolicy::ScheduleForExecutionOnMainThread; }
	virtual bool								IsProcessWindowVisible () const override	{ return false; }
	virtual void								OnResponseValidationFailed (const GS::ObjectState& /*response*/) const override {}
};

// Ping: nama add-on, versi add-on, versi ArchiCAD, nama proyek.
class PingCommand : public CommandBase {
public:
	virtual GS::String		GetName () const override { return "Ping"; }
	virtual GS::ObjectState	Execute (const GS::ObjectState& parameters, GS::ProcessControl& processControl) const override;
};

// GetAnalyticalModel: node, anggota batang, perletakan, beban, load case, kombinasi.
// Nilai dikirim MENTAH dalam satuan internal ArchiCAD; konversi hanya di bridge/.
class GetAnalyticalModelCommand : public CommandBase {
public:
	virtual GS::String		GetName () const override { return "GetAnalyticalModel"; }
	virtual GS::ObjectState	Execute (const GS::ObjectState& parameters, GS::ProcessControl& processControl) const override;
};

} // namespace ArchiStruktur

#endif
