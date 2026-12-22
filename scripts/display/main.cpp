// SPDX-License-Identifier: GPL-3.0-only
#define TESLA_INIT_IMPL
#include <tesla.hpp>
#include <cstdio>
#include <cerrno>

namespace {
constexpr char file[] = "sdmc:/config/nx-pilot-screen-off.flag";
constexpr char signature[] = "NX Pilot 1\n";
int setting() {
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
bool save(bool enabled) {
    const int prior = setting();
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
    return ok && setting() == int(enabled);
}
}
class ScreenGui : public tsl::Gui {
public:
    tsl::elm::Element* createUI() override {
        auto frame = new tsl::elm::OverlayFrame("NX Pilot", "Display");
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
        frame->setContent(list);
        return frame;
    }
};
class PilotDisplay : public tsl::Overlay {
public:
    std::unique_ptr<tsl::Gui> loadInitialGui() override { return initially<ScreenGui>(); }
};
int main(int argc, char **argv) { return tsl::loop<PilotDisplay>(argc,argv); }
