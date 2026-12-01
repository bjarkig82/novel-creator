"""Trusted fingerprints for refreshing shipped notebook workflows."""
# LF-normalized, host-rendered guides shipped in 0.10.8 (qualified source
# 8e8b42a5c6abbf2b9277f51a3fdd5f22b0738c16). Retrospective and help also
# shipped unchanged in 0.10.7 (7f1f0f6). Carry-forward needs a matching
# committed notebook snapshot and matching incoming bytes for the same layout.
SHIPPED_GUIDES_0108 = {
    'retrospective.md': {
        ('codex', 'project'): '3d2d1baad9cab64e3e54b73f0c3aefa1213a7c6f75c4be151d000038ddbfcfe7',
        ('codex', 'plugin'): 'a4e7c193338750debdd6b9d834f4906b8568eae75549fc40f83b5afc846e97f8',
        ('claude', 'project'): 'cfd320c3652fca222b761560914ccc37337ece58b5a5e8f93a69893bfe6655f8',
        ('claude', 'plugin'): '4465c2aaea57897d64d97d03eece8ad13cb04cf065593ffb903bd04f0051b3dd',
        ('both', 'project'): '9987292d362a62f7b8e528aa0a2dcb9e13d56ae72ab419d8631625eab6eaca16',
        ('both', 'plugin'): '67e9f167075a9e6c239da0e458965454be84e1a3a638beb4b8a73cb881a76e50',
    },
    'debugging.md': {
        ('codex', 'project'): '84171845b205c4644c4afa98d8a68f77fd89a4676fabbd31e6bcf297791bf792',
        ('codex', 'plugin'): '84171845b205c4644c4afa98d8a68f77fd89a4676fabbd31e6bcf297791bf792',
        ('claude', 'project'): '84171845b205c4644c4afa98d8a68f77fd89a4676fabbd31e6bcf297791bf792',
        ('claude', 'plugin'): '84171845b205c4644c4afa98d8a68f77fd89a4676fabbd31e6bcf297791bf792',
        ('both', 'project'): '84171845b205c4644c4afa98d8a68f77fd89a4676fabbd31e6bcf297791bf792',
        ('both', 'plugin'): '84171845b205c4644c4afa98d8a68f77fd89a4676fabbd31e6bcf297791bf792',
    },
    'help.md': {
        ('codex', 'project'): '8724c965afdb40a2e0f1685779ca8e08e51280ca8242441dacb68c518512d390',
        ('codex', 'plugin'): 'd3f8b9a6eafe80ddd35abb92fcda8d8c407bc4cdcae5853c05b7963a1c49de8b',
        ('claude', 'project'): '3924c48a7a536e0a45ef8254a62bf49e1c580e2bb56a39b71c677555a05947e8',
        ('claude', 'plugin'): '15d71ac9147691e2e435647187c680efee3ce5997afc027ef4560cb1c13dd02e',
        ('both', 'project'): '7051bcc766478c02b137be7df86d6ce1cc524b489505a4ea6da05624c338521b',
        ('both', 'plugin'): '67c527a0bf7c19f6af9675b519b9e2cca66867dbcc61b10a2ea339e5d30ad482',
    },
    'conversation.md': {
        ('codex', 'project'): '6e03720ad155d8edde0252101b5cb24eef868a831d126b55c2d9db8f777a9e30',
        ('codex', 'plugin'): '51be0448f7ecb72d8f0e843f7debc2710b31becc25c1b1e013b71bac4951bc27',
        ('claude', 'project'): '0cab377748c517281473a0c98ee3cb2b2ddceb771264d5bf1d2cf7db4fb5b964',
        ('claude', 'plugin'): '50cdd6747306a8505ac8718e431dd60fc328a86bd55d8445f494db0db5563bb0',
        ('both', 'project'): '986de6cafb4635817a7e79f257fb30d742155254f1d90651b48b814a8f73c86d',
        ('both', 'plugin'): '3831b1535eaf81e6d62fc3c48efd29a39ee04586beeb4a555b7d3fe15447fd75',
    },
}

# Released 0.10.2 additions are frozen from immutable commit
# 6259a15a73b7de93b7a0388feb90c451c6cf36b6; see
# tests/fixtures/session-guidance-0.10.2/README.md for source provenance.
KNOWN = {
    # Exact released 0.10.2 retrospective; frozen fixture documents source.
    'retrospective.md': frozenset(['40405cec89c84c316fe841f92b48cd17e484359ca4edd6ed07f6ba21aedcc0f4', '5368bbecf6aea0c663ef8c4d5e7a921003026ed78a89366ff16f2a0cc1574dc4', '5c72a2ec75f1f4df145ee79678e15a421b6999a766aa24ec1d01a480e0f0c8e4', 'b2924afb8d401f90e6905ef490a762d1a1e286eac6f1c012889387df260aa8e9', 'bf52d12c9fe5c92d6f64183dc459d91ea028af0b362ff6a9adbdfb0fc576a69e', 'f8eb8354e0ad2bf4a40edcbb92b632dfc657474885100d0b218464d3ce39351f']),
    'conversation.md': frozenset(['1b0f27b5a133e65571b9d487d48611fc38fe0cef68e9d2440b1ff0d79eec6def', '5b1bf354f929bc0adf72f3f893d11f1e0a77e81b485344d25dbdbc7182173236', '99c6a23d2439bef32a6a59289c4d9cd392ee9667acca725fd6918357d624d2a2', '9be000952e7caf5edd9690ead66aadbe8ebc354cfeab63f7afed6fd7988090ac', 'dfe01a61e53b9ec8a960714baea28719fc8eaa94a1491eafd10fe1f619c361cd', 'ffc4f995460960dcc393de8c33b63b6202c0acb264db23ffc843babdf69b840c', '010118bd817f4a406e52e345a23e97c294274090d243f1aa3b91b598f1d1f7e8', '1dcba9b07d905ec4c159ec480cbff234940e3ed42559652f04138ebc1f7f9c67', '220c5c63d675728ec5ea0e753ddb9380e1c82c3431e84d181a61e24e36362e04', '3c8447d48d1a0355193fa9288fa21107889adfc31cb1db99cc92e33820ca8066', '443ba6b67bf7807bee929a344942629410259344b9226eceed2bf79a90362380', '48e6dfcf686c377d9282241619b55a4dc47145977a5774cdf8cb4596fa6ed8bb', '79d8924f0dcfc7dfcdc8728b69c53d021169cd4c2bfd07a1ef6acd2baa61692c', '8480bb4ec9d68e17d4ae63c1d38241d5d5d27a2d78c195b1a9708b9bc842c1ef', '8966d22d44c6b7344f37b9871c16147980e0fa47c5ddb2385ecd8102d71422f2', '8cf503cc7af3df2e4408c0a163a0e04c06824d9b73a2e31e4be31b9361358656', 'bd9d9a4293575544f080ebe49ee84024dc12a0ac00aabfa7141bdb41209e07b1', 'f04a1c0fd300c63f2dec7777aee4a6d9b78a027705c69ec2aec7438848eae234']),
    'debugging.md': frozenset(['150d8aa8c008b2a9b0dfa8962a7fca0410c9f8cdca06c81ab8e1463f77cd3859', '23b8ada16221ce4f08532529a79dcf6c705c436767e17855d5507f080db87388', '082637983c394396bd0448b314c1892dabce7ccdb3f3a3af140ad377ace1cad2', 'bb416e58740a67828cc3de7106ed670fc240d9d0e8caaf452dce0339cf72a1bb', 'e0720957f6296e9bbf58b8d0adedc531eb5bbd12feec00ef73605a52dfbf6ade', 'f75990d434e77809839a951dc30d2fa6d3ac16e56f6b016888f00c2d5f8a3009']),
    'help.md': frozenset(['03e1988259f6617a685bfb981bf1adecbad1e0c50891df6c4bd6a27df03a8243', '97878836cf0f0cde39d4298cb5b8b8f2b5a3929b27a31d719cec0fa768f96423', 'a7b5bdd11509c04cd4cccceb997fed23d74ed9a8d66633cbbc051c237b6e55d7', 'c12d5a57442d484573efc80de8171e87821baaa41520a7a418828b0e5903e866', 'd6542c65dbe401eeeb539019f7f75c181205f53323cf71a7efeef07ae9f6439a', 'e67b0995b540301e3200ad8d121dc60209d81bf3499399e97ee8c9e4d426d00f']),
}

# Earlier conversation guides from hash-verified public PyPI wheels.
# Installed guides are identical across English and Icelandic within each layout.
KNOWN['conversation.md'] |= frozenset({
    '40cfd7d8bf4b2cec8bbfd03ba91dcdea4ddeb0f9c35efe97ce81209752c0953e',  # 0.4.0
    'a22b7ccb25482a1af5d98887e8675bfbe9140f76c91f67441614eeb32f237409',  # 0.5.0
    '31b0ef7cc4f03a9e059733101d388c5ae3622801577951d557143ee1186e70f9',  # 0.6.0
    '0c2e6c1ff9532ebf8d20f9ac8d2a09ef4281af671fd44993abae5caeff357435',  # 0.7.0–0.8.0 Codex/project
    'baf2ebcb94b5ac165f0ce13c4f73b759d55b0bbb94bff1fac4a8cb938b1e1451',  # 0.8.0 Codex/plugin
    '696390fcf99afdfa50d1543c76f9e9f49e8870572ecfd792e65b29351ded1a3e',  # 0.8.0 Claude/project
    '5e7f3223a37a04f41a188b9f60fdf396ae514abfb7716067d0c965efcebf5d5c',  # 0.8.0 Claude/plugin
    'fdf5b9a436681a6067b7f4696e888825adff986a75074a43896ca7a60c457a47',  # 0.8.0 Both/project
    '49db561bfe6369697d072284c977928b9050dca26c73ebd7e8ed585925ec8fc9',  # 0.8.0 Both/plugin
    'ddc069bbcc25162775366f0b45599a2cea6347464483c848e2905905981136ce',  # 0.9.0 Codex/project
    'd96e5bbcc877dbc547af89b375244725f30411ed01613a3eb96ae16347d4d9c7',  # 0.9.0 Codex/plugin
    'e66862c70ce4a4c6d25c0110b3cc853beba7f4c9bff7a87a1bd06e776a83f112',  # 0.9.0 Claude/project
    '77446b717b655cdd3f4c128124152104850d42c1223a92cbd4011464471ffb28',  # 0.9.0 Claude/plugin
    '7547531bc718d08a49a6df1beb293c828f7f5a92740951424e85f4772b7291bf',  # 0.9.0 Both/project
    'b561d6ef4be5ee55a10a71baea36846a7a32de231092d95945142c1cfa40a07a',  # 0.9.0 Both/plugin
})

# Published 0.8.0 help guide rendered by the same hash-verified wheel.
KNOWN['help.md'] |= frozenset({
    '6fb17350dcf24828279d1ab7417fb05fc6cba4df2dd7cede83ab0ff5279908e0',  # Codex/project
    'ba5feaf0262c51b3a198fe7ddecd00c46476cdb337a6ca1276dec6136c383f62',  # Codex/plugin
    '6444dfac74fbe9f7bfa94afe90180d4582f318ae33357a939301364f87561c2a',  # Claude/project
    'fe73c513f5b10487f158db974463b391a757fe260146185cfc1f0c7e0a501294',  # Claude/plugin
    'c8813c4a2305064a56210ec5ad7434e9e03cf9b72042b370bd9d5db25e41f199',  # Both/project
    'b22830bebbd0e0f46b53f17a3032e49b83027359f95a3c91d3e54d0586df8112',  # Both/plugin
})

# Exact released 0.10.4 notebook resources from 3a6807c, rendered for each host/skill source.
KNOWN['debugging.md'] |= frozenset({'4fbfa3bab213d418ab46f668da24b7fe203e6637739e9e7f1f49eb82a8a65e44'})
KNOWN['conversation.md'] |= frozenset({
    '27086e663b497c88ce0932021fed61cb9f0d1d619795c349eef3c3a5eecd1af5',  # Codex/project
    'c94dd6c6a9bcdf75d4d04329556da7872a5d8c8004cb3f8bb998b4fa33cfb9bf',  # Codex/plugin
    '1eedfb7aae8a2ea636ca891770fae450bbbfb02c2f04369da4ae23cd11798c97',  # Claude/project
    '89c575a9e6c20dfadc54251282e9cd624673daf5095bf565192e50c8af4c22f1',  # Claude/plugin
    'd4288ee6fe15bfd7705783518d14a56846da1b7c40054f5775ced4f55f546128',  # Both/project
    'be1819caa5a46585204a532e302e07f71db20e7cf798da90f6cc75ba65ab2a73',  # Both/plugin
})
KNOWN['help.md'] |= frozenset({
    '175a41e664ccf192359fbe1817e65e4dac4ee48541082952cee7644b5362c3b5',  # Codex/project
    '455df7fc9b2b404fe00a0e2598850a161c31d0653310c10ac6c163f58bab17fe',  # Codex/plugin
    '91a18cd1bea62ff85138ba14a9ce1120996fa2738a45777f09111fa346da95b9',  # Claude/project
    '70049f309dfaf94783b31f59be847b44ac23c8fb48fb568b4ecbf5eb98739e05',  # Claude/plugin
    '8974d0adaf1798492561625c9acab51f3eef09177c939dc0436ceb1c3b5a3a02',  # Both/project
    '01a98b25535644266ec6ec49c7d2a2b71c644cfea922ce44023fe0fcc2666a2c',  # Both/plugin
})
PREVIOUS_PROJECT_SKILLS = {
    'codex': 'a7dc6e2f38236cca032f0c3f6760d75aa06058f36b799a41a3422471a33e9448',
    'claude': '439e5dcd13b196ca0ce9e23b778ba7c82d5cda613f17bc699802219e7b782f47',
}

# Exact released 0.10.3 conversation guide rendered for each host/skill source,
# from tests/fixtures/session-guidance-0.10.3/conversation.md.
KNOWN['conversation.md'] |= frozenset({
    'd1cea99c20586a85948277cbf6822ad73b53ab35d80fe12c4029fff3670bf3a3',  # Codex/project
    '76cfc2c1819a97e9b685133156e7b62cbfb249c13a46d27b598bfeedebe09a9a',  # Codex/plugin
    'c3dda002376380371803e69f08ca6752e2c2d92adf45f761506352091eb3a419',  # Claude/project
    '7ed0ffc472683bf3e7c319f9f2e00f5cf4ca30ec7477483494a09171ac574e56',  # Claude/plugin
    '7967cd4c3620b74d1d4423f5f9b6547a8ab382906dc4d8df2942d3c42d67a383',  # Both/project
    'c2da78e087b6800a1102a8e473b6cc36f40b60b9d926ea2a0cabc6d87e402cf9',  # Both/plugin
})

# Exact released 0.10.4 retrospective guide rendered for each host/skill source.
KNOWN['retrospective.md'] |= frozenset({
    '2975c6424003fbf6b45b39822e0985c0524bdcde1a60604b07a3e37e2af9c17e',  # Codex/project
    '90b0022da5ac90023cf88023bdc76bf880c0aa5a5863c9c60f6ffcb1870f0497',  # Codex/plugin
    'b15dfe00698684bfc57ffc188e012c84ab3b91a409edeb03d635325af91c335a',  # Claude/project
    '0396fe76a5019a48cc543f4af43daab64858098f6afb39039ffec32841759cfc',  # Claude/plugin
    '21a1e90cea96115abbdbac2e94a0ab48de2f9a1b65ef6fee317a89565636cec5',  # Both/project
    'd11895243dceb40912ad4b45626114949a8e5b3f482a31927b793bf75cfdf846',  # Both/plugin
})

# Published 0.10.5 help guide rendered by the hash-verified wheel.
KNOWN['help.md'] |= frozenset({
    '2a4fdc6069c4aba26b696e66c741077c9aee41c4de730dbb62d72a7469f4c6ca',  # codex/project
    'e9033b7b1d75f5ef033ac4ae9ad0b7b392770e7aadee774dac0e459e758e5290',  # codex/plugin
    '667cb115e8d869c63d3969175196fa06e0d79d67b4ba96d4747c2dec61ec10f1',  # claude/project
    '02b48364d98fbd38a9d4422c9d88e1a3e25c6a6ccdbf721eadde72566074d20c',  # claude/plugin
    'a69a70938026b3ede244a87be16046a6737816c53d39dff55e6aa70c0842a65a',  # both/project
    '4c4a3ca93dea6391949d61952e3e5bf673d90fb8d063dca4aad9c89b18fbd153',  # both/plugin
})

# Published 0.10.5 conversation guide from the verified wheel, rendered per
# host/skill source. See tests/fixtures/session-guidance-0.10.5/README.md.
KNOWN['conversation.md'] |= frozenset({
    'ffbace2ddacbbe95a5dda5a38dc68540b0dc51c790e61de0502ab61051ffb0de',  # Codex/project
    '7daa12e2469e257e23775b3322ea446ef9e1ceb0e82a7f9cb1c00a6287bb42d4',  # Codex/plugin
    'd1afc2f633304fe4a43b61bd85c9906c858d2c393932aa9b7fbfac29d0de1133',  # Claude/project
    'dbaceeb30030e54140aafb4b385ff6ed19e4dc178e6898c931050712d3e797a6',  # Claude/plugin
    'f047c2080506bf96befc6500a0bdc76d6296e5d1c9a7f3ff38df8d26a3d5b70e',  # Both/project
    '1d37b9817a90b0f75fb749a61c7ed4087cce3709457934c9149e843192c3ccfb',  # Both/plugin
})

# v0.10.5 notebook/workflows/retrospective.md from 7e1dc48020bdf078555e5dbdf62cf5247547e7df.
KNOWN['retrospective.md'] |= frozenset({
    'df76c4ff8f41d969dcfb2fab3ddcc69f979d8b234c6ee88d5b41a59b5d261cf4',  # Codex/project
    '4af4e75519daa066caf14188a75f307dd343dd85842cc128e25dd1b6f6c9ac41',  # Codex/plugin
    '0bf419ab97fb86fa7081aa0fc64d25ef0d0cac53495319f509c500b32336b9b9',  # Claude/project
    'a68410df1e81e89554501ec88322a92595109c3ffba2dcfa67872e5d02aa8cf8',  # Claude/plugin
    '7565efb76d31b91913f68a7da6ae58fb6e28fdf09ee4248d625b7183cf93ca6c',  # Both/project
    'e256c4ee3c1242e8cf71ff98d804cbe5135bfd6082a4398de361a2cbb808cea6',  # Both/plugin
})

# Connector fallback guide from main commit 2b33d6aa81fde31868a7b9530cdd1175b739fd29.
KNOWN['retrospective.md'] |= frozenset({
    '265a4462f213d0e703bb41a69315961fd5637ac2ebc2c88d962d3ca5f5098644',  # Codex/project
    '71f669c635d0551d1c669322a9f7dcd91622f9bb17be7dd5ff3ef362741f9749',  # Codex/plugin
    '14aad1cf47d254dc92cb16ec8f3806112667f0d7faa103ca775c4269b7d609a3',  # Claude/project
    '87b4d2f174ab53cf771deaed94c964576818ad195ff5e915bb342c0b3164b196',  # Claude/plugin
    '4782996c8bfe31aa3518692d35d435a9a2e38123b915569e8e1472e83f6b036b',  # Both/project
    'c168b4ec1a992e3e812db7aaf9ceaac1620ea30d4c92be516783dffdb9f5f546',  # Both/plugin
})

# Published 0.10.6 conversation guide rendered by the hash-verified wheel.
KNOWN['conversation.md'] |= frozenset({
    '664678541bf1a79619e6cc59509a4b60615b6f21f89dbdf72c44799f77f8555f',  # Codex/project
    '8bcb419467dedf9e9af8eb866332caa2850b9683964ae0233781cef76ee68206',  # Codex/plugin
    '4138245909c75f8a0851ee3191e126235c59d6740fadf4a592fd640b2764ec87',  # Claude/project
    '36a2ae44e4642a0dbb6cbfc41055fa97186ccfc4626f8aa745dc0a052c78f207',  # Claude/plugin
    'd0ac5c932a3acc0c01d80ca92deae3d7b5de6ba0bf930c6c2e7844001b58eab2',  # Both/project
    'bfac5ce0c9e8f517e92e073ad8c96e87c1865c275182c54fa99d39e01034aa96',  # Both/plugin
})

# Published 0.10.6 retrospective guide rendered by the hash-verified wheel.
KNOWN['retrospective.md'] |= frozenset({
    '577e9aedce1baa2dc2e185f7967cf4ba7080cee39ffa3b532914b8ee40990d54',  # Codex/project
    'f21ff6b6cd8668e4457ee69caea3bccd550aa5c7c80844f5e4c803fb3d9baa5c',  # Codex/plugin
    '07ef23a32bf7b792d192b845f965ce7aae1365e6128299f5f9db207f17266871',  # Claude/project
    'e653bba0edfbd9d0405235a1bbe60aef939b726e97ecd11bc0934aab63e5402d',  # Claude/plugin
    'c03b5b1c5fa73418bc9e939926555213c28c60e02b82b4e42a2382bd4150fd9a',  # Both/project
    'fba96e286d0cc59a7cef5a0b1498e67413d50654aa28497052071e631950de39',  # Both/plugin
})

SESSION_BLOCKS = ("<!-- novel-creator:session-guidance:start -->\nFollow the revised [conversation and save rules](.novel-notebook/workflows/conversation.md),\n[character-development boundary](.novel-notebook/workflows/character-development.md)\nand [role ownership](.novel-notebook/workflows/agents.md). These shared rules\nclarify older general save wording: writer approval, verified file saves and\nverified local Git checkpoints are distinct. Approved but unwritten work remains\nunsaved; saved files can have a pending checkpoint. Keep character-development\ndrafts in chat until explicit save authority, including during a pending save.\nUse the host's approved scoped access route when available for an authorized\ncheckpoint, preserving unrelated staging; otherwise disclose the limitation.\nFor an explicitly requested local notebook retrospective, follow the read-only\n[debugging guide](.novel-notebook/workflows/debugging.md#local-notebook-retrospective)\non writer-selected public evidence. This adds no retrospective CLI, capture\nactivation, upload or publication authority.\n<!-- novel-creator:session-guidance:end -->", "<!-- novel-creator:session-guidance:start -->\nFollow the revised [conversation and save rules](.novel-notebook/workflows/conversation.md),\n[character-development boundary](.novel-notebook/workflows/character-development.md)\nand [role ownership](.novel-notebook/workflows/agents.md). These shared rules\nclarify older general save wording: writer approval, verified file saves and\nverified local Git checkpoints are distinct. Approved but unwritten work remains\nunsaved; saved files can have a pending checkpoint. Keep character-development\ndrafts in chat until explicit save authority, including during a pending save.\nUse the host's approved scoped access route when available for an authorized\ncheckpoint, preserving unrelated staging; otherwise disclose the limitation.\nFor a requested retrospective or active-session opt-in at explicit closure,\nfollow the [retrospective workflow](.novel-notebook/workflows/retrospective.md).\nStop known current debugging before review and keep it off. Exact outgoing\nissue/attachment approval is required before sharing; no story save or commit.\n<!-- novel-creator:session-guidance:end -->")

# Pre-project-config workflow snapshots from 2b33d6aa81fde31868a7b9530cdd1175b739fd29.
KNOWN['conversation.md'] |= frozenset({
    'ffbace2ddacbbe95a5dda5a38dc68540b0dc51c790e61de0502ab61051ffb0de',  # codex/project
    '7daa12e2469e257e23775b3322ea446ef9e1ceb0e82a7f9cb1c00a6287bb42d4',  # codex/plugin
    'd1afc2f633304fe4a43b61bd85c9906c858d2c393932aa9b7fbfac29d0de1133',  # claude/project
    'dbaceeb30030e54140aafb4b385ff6ed19e4dc178e6898c931050712d3e797a6',  # claude/plugin
    'f047c2080506bf96befc6500a0bdc76d6296e5d1c9a7f3ff38df8d26a3d5b70e',  # both/project
    '1d37b9817a90b0f75fb749a61c7ed4087cce3709457934c9149e843192c3ccfb',  # both/plugin
})
KNOWN['debugging.md'] |= frozenset({
    '2207ac793b475250bdcf0e797c1541800d4e46a705e1a8221fbe2bbc43fcdfe5',  # codex/project, codex/plugin, claude/project, claude/plugin, both/project, both/plugin
})

# Published 0.10.7 conversation guide from qualified source commit 7f1f0f6.
KNOWN['conversation.md'] |= frozenset({
    '550c4146e956bdc833bd7c695604a2e2b4b8ec5f541c59cccf490279a7052110',  # Codex/project
    'd54014705cfd1fc27a21cf1923676e96cda9423a8a8d5428704faf1afc1b3dc3',  # Codex/plugin
    'ff785d6f2def02940c7d000e2fd8ebe458f52ba330c8ea6b31f02d2e7e538953',  # Claude/project
    'd686a6c609542c133cf3a4f631558e1cbb8b6e3dd60e65276b4cd9a0916014f5',  # Claude/plugin
    'c1702b10c222d5d427a4b854da5f57a1ecf60accbecf17469986cab2f232cb4e',  # Both/project
    '643541a34a02bd924b9eafe4da156ae422bded3d4f1a594ad5d190ff9fe53c06',  # Both/plugin
})

# Published 0.10.8 conversation guide rendered by the hash-verified wheel.
KNOWN['conversation.md'] |= frozenset({
    '6e03720ad155d8edde0252101b5cb24eef868a831d126b55c2d9db8f777a9e30',  # Codex/project
    '51be0448f7ecb72d8f0e843f7debc2710b31becc25c1b1e013b71bac4951bc27',  # Codex/plugin
    '0cab377748c517281473a0c98ee3cb2b2ddceb771264d5bf1d2cf7db4fb5b964',  # Claude/project
    '50cdd6747306a8505ac8718e431dd60fc328a86bd55d8445f494db0db5563bb0',  # Claude/plugin
    '986de6cafb4635817a7e79f257fb30d742155254f1d90651b48b814a8f73c86d',  # Both/project
    '3831b1535eaf81e6d62fc3c48efd29a39ee04586beeb4a555b7d3fe15447fd75',  # Both/plugin
})
