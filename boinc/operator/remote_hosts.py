import logging

# Home Assistant Core runs on the host network, so its connections reach this container from the
# gateway of Supervisor's `hassio` network, which Supervisor's DNS publishes under this name. The
# client resolves the names in this file itself when it starts. Listing it is what lets the
# integration that discovery announces this client to connect with no setup. It also has a cost:
# any entry at all makes the client listen beyond localhost, and everything else on the host
# network arrives from the same address. The password is what keeps those out, which is why an
# empty one leaves Home Assistant out of the list.
HOME_ASSISTANT_HOST = 'homeassistant'

def prepare_remote_hosts(data_folder: str, remote_hosts: list[str] | None, allow_home_assistant: bool = True) -> None:
    hosts = list(remote_hosts or [])

    if allow_home_assistant and HOME_ASSISTANT_HOST not in hosts:
        hosts.append(HOME_ASSISTANT_HOST)

    with open(f'{data_folder}/remote_hosts.cfg', 'w') as f:
        if not hosts:
            logging.debug(f'No remote hosts to write')
        for remote_host in hosts:
            f.write(f'{remote_host}\n')
            logging.debug(f'Writing remote host {remote_host}')
