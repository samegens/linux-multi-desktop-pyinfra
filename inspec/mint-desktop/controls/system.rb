username = input('username')

# Services

ssh_service_name = os.debian? ? 'ssh' : 'sshd'

control "#{ssh_service_name} service is enabled and running" do
  tag :system
  describe service(ssh_service_name) do
    it { should be_enabled }
    it { should be_running }
  end
end

['docker'].each do |svc|
  control "#{svc} service is enabled and running" do
    tag :system
    describe service(svc) do
      it { should be_enabled }
      it { should be_running }
    end
  end
end

control "k3s service is enabled and running" do
  tag :system
  describe service('k3s') do
    it { should be_enabled }
    it { should be_running }
  end
end

# Group memberships

control "user is in docker group" do
  tag :system
  describe user(username) do
    its('groups') { should include 'docker' }
  end
end

['video', 'dialout'].each do |grp|
  control "user is in #{grp} group" do
    tag :system
    describe user(username) do
      its('groups') { should include grp }
    end
  end
end

control "homeserver-public NFS share is mounted and accessible" do
  tag :system
  describe mount('/mnt/homeserver-public') do
    it { should be_mounted }
  end
  describe command('ls /mnt/homeserver-public') do
    its('exit_status') { should eq 0 }
  end
end

control "homeserver-public NFS share mounts on demand and fails instead of hanging" do
  tag :system
  describe command('systemctl is-active "$(systemd-escape -p --suffix=automount /mnt/homeserver-public)"') do
    its('stdout') { should eq "active\n" }
  end
  describe command('ls /mnt/homeserver-public >/dev/null && findmnt -n -t nfs,nfs4 -o OPTIONS /mnt/homeserver-public') do
    its('stdout') { should match(/(^|,)soft(,|$)/) }
  end
end

control "homeserver-public NFS share is in fstab" do
  tag :system
  describe file('/etc/fstab') do
    its('content') { should match %r{^cubi:/data/public\s+/mnt/homeserver-public\s+nfs\s} }
  end
end

control "homeserver-data SSHFS share is mounted and accessible" do
  tag :system
  describe mount('/mnt/homeserver-data') do
    it { should be_mounted }
  end
  describe command('ls /mnt/homeserver-data') do
    its('exit_status') { should eq 0 }
  end
end

control "homeserver-data SSHFS share is in fstab" do
  tag :system
  describe file('/etc/fstab') do
    its('content') { should match %r{^sam@homeserver:/data\s+/mnt/homeserver-data\s+fuse\.sshfs\s} }
  end
end

# TODO: uncomment once a vm.max_map_count / OpenSearch module is built (deferred)
# control "vm.max_map_count is set to 262144 for OpenSearch" do
#   describe kernel_parameter('vm.max_map_count') do
#     its('value') { should eq 262144 }
#   end
# end

# Custom /etc/hosts entries

control "hosts file contains custom entries block" do
  tag :system
  describe file('/etc/hosts') do
    its('content') { should match /# BEGIN PYINFRA MANAGED BLOCK - HOSTS/ }
    its('content') { should match /liteserver/ }
    its('content') { should match /kuard\.local/ }
    its('content') { should match /# END PYINFRA MANAGED BLOCK - HOSTS/ }
  end
end

# Kernel parameters

{
  'fs.inotify.max_user_watches' => 524288,
  'fs.inotify.max_user_instances' => 512,
}.each do |param, expected|
  control "#{param} is set to #{expected}" do
    tag :system
    describe kernel_parameter(param) do
      its('value') { should eq expected }
    end
  end
end

# Locale

control "locale is set to en_US.UTF-8" do
  tag :system
  describe command('localectl status') do
    its('stdout') { should match /LANG=en_US\.UTF-8/ }
  end
end

control "right Alt is configured as compose key" do
  tag :system
  if os.debian?
    describe file('/etc/default/keyboard') do
      its('content') { should match /XKBOPTIONS="?compose:ralt"?/ }
    end
  else
    describe command('localectl status') do
      its('stdout') { should match /X11 Options:.*compose:ralt/ }
    end
  end
end

control "Super+L locks the screen instead of toggling Looking Glass" do
  tag :system
  if os.debian?
    # Cinnamon ships Super+L bound to its Looking Glass debugger by default - see
    # pyinfra/modules/lock_screen.py's docstring.
    describe command('gsettings get org.cinnamon.desktop.keybindings looking-glass-keybinding') do
      its('stdout') { should_not match /<Super>l/i }
    end
    describe command('gsettings get org.cinnamon.desktop.keybindings.media-keys screensaver') do
      its('stdout') { should match /<Super>l/i }
    end
  else
    # KDE Plasma already binds Meta+L to "Lock Session" out of the box - confirmed live
    # against localhost, nothing for this repo to configure there.
    describe command("grep '^Lock Session=' /home/#{username}/.config/kglobalshortcutsrc") do
      its('stdout') { should match /Meta\+L/i }
    end
  end
end

control "the top-left screen corner does not open KDE's overview" do
  tag :system
  only_if('this is a KDE Plasma host') { command('plasmashell').exist? }
  kwinrc = "/home/#{username}/.config/kwinrc"
  describe command("kreadconfig6 --file #{kwinrc} --group Effect-overview --key BorderActivate") do
    its('stdout.strip') { should eq '9' }
  end
end

# Config files

control "go PATH script is in place" do
  tag :system
  describe file('/etc/profile.d/go.sh') do
    it { should exist }
    its('content') { should match %r{/usr/local/go/bin} }
  end
end

# SSH

control "ssh directory has correct permissions" do
  tag :system
  describe file("/home/#{username}/.ssh") do
    it { should be_directory }
    its('mode') { should cmp '0700' }
    its('owner') { should eq username }
  end
end

control "ssh config is in place with correct permissions" do
  tag :system
  describe file("/home/#{username}/.ssh/config") do
    it { should exist }
    its('mode') { should cmp '0600' }
    its('owner') { should eq username }
  end
end

ssh_keys = [
  'cubi', 'fitpc', 'fitlet', 'fitlet-tst', 'fitlet-acc', 'liteserver', 'liteserver-tst',
  'github_samegens', 'github_blauwe-lucht', 'gitlab', 'github_adopteerregenwoud', 'bhosted',
  'desktop',
]
ssh_keys.each do |key_name|
  control "SSH private key #{key_name} is installed with correct permissions" do
    tag :system
    describe file("/home/#{username}/.ssh/#{key_name}") do
      it { should exist }
      its('mode') { should cmp '0600' }
      its('owner') { should eq username }
    end
  end

  control "SSH public key #{key_name}.pub is installed" do
    tag :system
    describe file("/home/#{username}/.ssh/#{key_name}.pub") do
      it { should exist }
      its('owner') { should eq username }
    end
  end
end

control "homeserver key symlinks point to cubi" do
  tag :system
  describe file("/home/#{username}/.ssh/homeserver") do
    it { should be_symlink }
    it { should exist }
  end
  describe file("/home/#{username}/.ssh/homeserver.pub") do
    it { should be_symlink }
    it { should exist }
  end
end

control "desktop public key is authorized for inbound SSH" do
  tag :system
  # Public key, not secret - matches pyinfra/files/ssh/desktop.pub. Hardcoded rather than read
  # from that file: inspec's file() resource reads the *target's* filesystem, not the profile's
  # own, and there's no existing convention here for reading a local repo file from a control.
  desktop_pub_key = 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMr1zGL2K6JjxlIwmQ2T0WisDIDa5zY1nrTXdCib8380 sebastiaan@desktop-mesh'
  describe file("/home/#{username}/.ssh/authorized_keys") do
    it { should exist }
    its('mode') { should cmp '0600' }
    its('content') { should include desktop_pub_key }
  end
end

# Root's own keys under /root/.ssh (mode 0700) aren't checked here - the test user can't stat
# inside /root without sudo, and this repo doesn't grant the test user broader sudo access just
# for that. Verified manually instead: `sudo ls -la /root/.ssh` on mint_vm after a real deploy.

# Only tests machines that are publicly reachable, we may be running the tests from
# outside the local network.
ssh_simple_auth_checks = {
  'github.com' => /successfully authenticated/,
  'github.com-blauwe-lucht' => /successfully authenticated/,
# broken, fix later  'github_adopteerregenwoud' => /successfully authenticated/,
  'gitlab.com' => /Welcome to GitLab/,
}
ssh_simple_auth_checks.each do |host_alias, expected_output|
  control "ssh key auth works for #{host_alias}" do
    tag :system
    describe command("ssh -T -o BatchMode=yes -o StrictHostKeyChecking=no #{host_alias} 2>&1") do
      its('stdout') { should match expected_output }
    end
  end
end

ssh_checks = [
  'bhosted',
  'liteserver',
# broken, fix later  'backup_server',
  'thuis',
  # LAN-only, unlike the entries above - only passes when run from inside the home network,
  # and only once all three of framework16/dell_laptop/raaf have actually been deployed
  # (mutual trust - each needs the others' desktop key already authorized).
  'fluitzwaan',
  'dell_laptop',
  'framework16',
]
ssh_checks.each do |host_alias|
  control "ssh works for #{host_alias}" do
    tag :system
    describe command("ssh -o BatchMode=yes -o StrictHostKeyChecking=no #{host_alias} -- echo success 2>&1") do
      its('stdout') { should match /success/ }
    end
  end
end

# Git config

control "git is configured correctly" do
  tag :system
  describe file("/home/#{username}/.gitconfig") do
    it { should exist }
    its('content') { should match /name\s*=\s*Sebastiaan/ }
    its('content') { should match /email\s*=\s*\S+/ }
    its('content') { should match /filemode\s*=\s*true/i }
    its('content') { should match /autosetupremote\s*=\s*true/i }
    its('content') { should match /defaultbranch\s*=\s*main/i }
    its('content') { should match /default\s*=\s*current/ }
  end
end

control "Python venv pyinfra-latest exists" do
  tag :system
  describe file("/home/#{username}/python3-venv/pyinfra-latest/bin/activate") do
    it { should exist }
    its('owner') { should eq username }
  end
end
