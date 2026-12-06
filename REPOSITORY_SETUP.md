# Repository Setup

Forge5 uses JsonCpp as a pinned Git submodule.

Upstream: https://github.com/open-source-parsers/jsoncpp

Required base commit:
93acc7b155048f1a66c43235cc205519f1e7a6ea

Clone the project:

    git clone --recurse-submodules https://github.com/akshatachavan996/Forge5.git

Initialize submodules in an existing clone:

    git submodule update --init --recursive

The upstream source is available at:

    vendor/jsoncpp

The five task packages are under tasks/task_01 through tasks/task_05.
