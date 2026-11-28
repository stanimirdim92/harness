<?php
function runtimeDirectory(): string { return sys_get_temp_dir() . '/tests-' . getmypid(); }
