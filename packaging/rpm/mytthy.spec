# Private binary candidate: preserve the exact measured release executable.
%global debug_package %{nil}
%global __os_install_post %{nil}

Name:           mytthy
Version:        0.1.0
Release:        0.1.preview%{?dist}
Summary:        Native Wayland terminal emulator (private preview)
# Project MIT plus the resolved default dependency expressions supplied by the builder.
License:        %{bundled_licenses}
Source0:        mytthy-%{version}.tar.gz
ExclusiveArch:  x86_64

# These are loaded at runtime and cannot be inferred from ELF DT_NEEDED.
Requires:       libwayland-client%{?_isa}
Requires:       libwayland-cursor%{?_isa}
Requires:       libxkbcommon%{?_isa}
# The default software renderer discovers fonts from the desktop filesystem.
Requires:       google-noto-sans-vf-fonts
Requires:       google-noto-sans-mono-vf-fonts

%description
Private evaluation candidate of the Iced/tiny-skia/Alacritty terminal frontend.
This unsigned package is not approved for redistribution. Release verification and signing remain pending. A native Wayland desktop and
an installed, configured account shell are part of the supported environment.

%prep
%setup -q

%build
# Cargo compilation is performed by build_private_rpm.py using locked dependencies.

%install
install -Dpm0755 mytthy %{buildroot}%{_bindir}/mytthy
install -Dpm0644 mytthy.desktop %{buildroot}%{_datadir}/applications/mytthy.desktop
install -Dpm0644 mytthy.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/mytthy.svg
install -Dpm0644 LICENSE %{buildroot}%{_licensedir}/mytthy/LICENSE
mkdir -p %{buildroot}%{_docdir}/mytthy
cp -a README.md PRIVATE-CANDIDATE.txt build-manifest.json third-party %{buildroot}%{_docdir}/mytthy/

%files
%{_bindir}/mytthy
%{_datadir}/applications/mytthy.desktop
%{_datadir}/icons/hicolor/scalable/apps/mytthy.svg
%dir %{_docdir}/mytthy
%doc %{_docdir}/mytthy/README.md
%doc %{_docdir}/mytthy/PRIVATE-CANDIDATE.txt
%doc %{_docdir}/mytthy/build-manifest.json
%license %{_docdir}/mytthy/third-party
%license %{_licensedir}/mytthy/LICENSE

%changelog
* Sun Dec 06 2026 mytthy contributors - 0.1.0-0.1.preview
- Prepare private Fedora 45 x86_64 preview candidate; release verification pending.
