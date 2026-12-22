// SPDX-License-Identifier: GPL-3.0-only
#define TESLA_INIT_IMPL
#include <tesla.hpp>
#include <cstdio>
#include <cerrno>

namespace {
constexpr char audio[] = "sdmc:/config/nx-pilot-audio.flag";
constexpr char transfer[] = "sdmc:/config/nx-pilot-ftp.flag";
constexpr char screen[] = "sdmc:/config/nx-pilot-screen-off.flag";
constexpr char signature[] = "NX Pilot 1\n";
int setting(const char *file = screen) {
    int value = -1;
    tsl::hlp::doWithSDCardHandle([&] {
        FILE *f = fopen(file, "rb");
        if (!f) {
            if (errno == ENOENT) value = 0;
            return;
        }
        char buf[sizeof(signature)]{};
        if (fread(buf, 1, sizeof(buf), f) == sizeof(signature)-1 &&
            !ferror(f) && !memcmp(buf, signature, sizeof(signature)-1)) value = 1;
        fclose(f);
    });
    return value;
}
bool save(bool enabled, const char *file = screen) {
    const int prior = setting(file);
    if (prior < 0 || prior == int(enabled)) return prior == int(enabled);
    bool ok = false;
    tsl::hlp::doWithSDCardHandle([&] {
        if (!enabled) {
            ok = remove(file) == 0;
            return;
        }
        FILE *f = fopen(file, "wb");
        if (!f) return;
        bool written = fwrite(signature, 1, sizeof(signature)-1, f) == sizeof(signature)-1;
        ok = fclose(f) == 0 && written;
        if (!ok) remove(file);
    });
    return ok && setting(file) == int(enabled);
}
}
class ScreenGui : public tsl::Gui {
public:
    tsl::elm::Element* createUI() override {
        auto frame = new tsl::elm::OverlayFrame("NX Pilot", "Test settings");
        auto list = new tsl::elm::List();
        int state = setting();
        if (state >= 0) {
            auto option = new tsl::elm::ToggleListItem("Screen off during tests", state == 1, "On", "Off");
            auto note = new tsl::elm::ListItem("Applies to the next test");
            option->setStateChangedListener([option,note](bool value) {
                bool ok = save(value);
                if (!ok) option->setState(setting() == 1);
                note->setText(ok ? "Applies to the next test" : "SD card write failed");
            });
            list->addItem(option);
            list->addItem(note);
        } else list->addItem(new tsl::elm::ListItem("Check SD card settings"));
        const int ftp = setting(transfer);
        if (ftp >= 0) {
            auto mode = new tsl::elm::ToggleListItem("File transfer", ftp == 1, "FTP", "USB");
            auto hint = new tsl::elm::ListItem(ftp ? "Pilot opens DBI FTP on trusted LAN" : "Start MTP in DBI");
            mode->setStateChangedListener([mode,hint](bool useFtp) {
                if (!save(useFtp, transfer)) {
                    mode->setState(setting(transfer) == 1);
                    hint->setText("SD card write failed");
                    return;
                }
                hint->setText(useFtp ? "Pilot opens DBI FTP on trusted LAN" : "Start MTP in DBI");
            });
            list->addItem(mode);
            list->addItem(hint);
        } else list->addItem(new tsl::elm::ListItem("Check transfer settings on SD"));
        const int analysis = setting(audio);
        if (analysis >= 0) {
            auto meter = new tsl::elm::ToggleListItem("Audio analysis", analysis == 1, "On", "Off");
            auto info = new tsl::elm::ListItem("O2NX metrics on next launch");
            meter->setStateChangedListener([meter,info](bool enabled) {
                bool ok = save(enabled, audio);
                if (!ok) meter->setState(setting(audio) == 1);
                info->setText(ok ? "O2NX metrics on next launch" : "SD card write failed");
            });
            list->addItem(meter);
            list->addItem(info);
        } else list->addItem(new tsl::elm::ListItem("Check audio settings on SD"));
        frame->setContent(list);
        return frame;
    }
};
class PilotDisplay : public tsl::Overlay {
public:
    std::unique_ptr<tsl::Gui> loadInitialGui() override { return initially<ScreenGui>(); }
};
int main(int argc, char **argv) { return tsl::loop<PilotDisplay>(argc,argv); }
