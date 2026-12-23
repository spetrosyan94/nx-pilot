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
        auto frame = new tsl::elm::OverlayFrame("NX Pilot", "Settings");
        auto list = new tsl::elm::List();
        auto add = [list](const char *label, const char *file,
                          const char *on, const char *off) {
            const int state = setting(file);
            if (state < 0) {
                list->addItem(new tsl::elm::ListItem(std::string(label) + " (SD error)"));
                return;
            }
            auto item = new tsl::elm::ToggleListItem(label, state == 1, on, off);
            item->setStateChangedListener([item, label, file](bool value) {
                if (save(value, file)) {
                    item->setText(label);
                    return;
                }
                item->setState(setting(file) == 1);
                item->setText(std::string(label) + " (SD error)");
            });
            list->addItem(item);
        };
        list->addItem(new tsl::elm::CategoryHeader("Screen on: press - and + together"));
        add("Auto screen off (20s)", screen, "On", "Off");
        add("Transfer", transfer, "FTP", "USB");
        add("Audio analysis", audio, "On", "Off");
        frame->setContent(list);
        return frame;
    }
};
class PilotDisplay : public tsl::Overlay {
public:
    std::unique_ptr<tsl::Gui> loadInitialGui() override { return initially<ScreenGui>(); }
};
int main(int argc, char **argv) { return tsl::loop<PilotDisplay>(argc,argv); }
