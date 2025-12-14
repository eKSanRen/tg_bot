package_code = {
    '80024': 'com.product.slots.happy',
    '80027': 'com.jif7s8he.g27lprkv',
    '80031': 'com.v31pqank.kj0osfpv',
    '80045': 'com.urhmps44.g45h508k',
}

def is_google_apk(agent_code):
    """
    判断是否在架包
    :param agent_code:
    :return:
    """

    return agent_code in package_code
